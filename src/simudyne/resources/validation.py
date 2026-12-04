"""
Validation Resource for the Pulse SDK.

Compares simulated LOB data against a historical day using distributional
metrics, impact response, Cont's stylised facts, cross-level volume
correlation, and the MIND/FID inception distances on DeepLOB embeddings.

Submit, then poll::

    job = client.validation.run(
        symbol="BARC", date="2026-06-17", provider="bmll", exchange="lse",
        sim_ids=[...],
    )
    result = client.validation.get_job(job["job_id"])
    result["distances"]["spread"]["l1"]        # per simulation
    result["stylised_fact_verdicts"]["heavy_tails"]

``run`` submits and returns; a validation of a real day takes minutes, so
``get_job`` is the status endpoint you call until it is done. ``list_jobs``
reaches past runs.

Selecting metrics
-----------------
One flag per metric — ``statistical``, ``stylised_facts``, ``impact``,
``volume_correlation``, ``fid``, ``mind``. Left as ``None`` each takes the
server's default, which is on for every area on every tier. Pass ``False`` to
skip an expensive pass.

Time window
-----------
``match_window`` chooses which stretch of the trading day is scored: ``True``
(the default) the historical day cut to the runs' own span, ``False`` the
whole day, ``["10:00", "10:30"]`` both sides cut to that interval.

Tick size
---------
Read off the historical day — the metadata sidecar, else pulse_format's own
metadata for that day's ``full_data.parquet``. It is not a parameter. The
result reports ``metadata["ticksize"]`` and ``metadata["ticksize_source"]``;
a source of ``"fallback"`` means none was found and 1.0 was assumed, which
puts the impact response in price units rather than ticks.

The historical gate
-------------------
Whether the historical half of the comparison comes back — the series in the
JSON *and* the historical trace on any rendered plot — is decided by your tier,
not by a parameter here. What is never gated: the L1 and Wasserstein
``distances``, the FID and MIND scores, and the true/false
``stylised_fact_verdicts`` for both the historical day and each simulation.
Those are derived scalars and booleans, not series, so every tier receives
them.

Comparing two datasets
----------------------
The historical day is only the default reference. ``reference_sim_id`` or
``reference_file`` replaces it, so two datasets, historical or generated, are
compared directly and whole, as they came: the reference is the first,
``sim_ids`` / ``sim_files`` the ones evaluated against it. Cut them as you
want beforehand::

    job = client.validation.run(
        symbol="BARC", date="2026-06-17", provider="bmll", exchange="lse",
        reference_file="rollout_a.parquet",
        sim_files=["rollout_b.parquet"],
    )

``symbol``, ``date``, ``provider`` and ``exchange`` still name the instrument
and its tick size. ``metadata["reference"]`` says what the runs were measured
against.
"""

import json
from collections.abc import Iterable
from pathlib import Path


RUN_PATH = "/validation/run"
UPLOAD_PATH = "/validation/run/upload"
JOBS_PATH = "/validation/jobs"

#: The API rejects more per job; checked client-side so a 26-file submission
#: fails before any bytes are uploaded.
MAX_SIM_FILES = 25

#: One flag per area of checking. Left unset each takes the server's default.
_AREA_FLAGS = (
    "statistical",
    "stylised_facts",
    "impact",
    "volume_correlation",
    "fid",
    "mind",
)

#: ``lob`` marks the frames as L2 snapshots, which switches off anything
#: needing the message stream; ``resample_method`` and ``sessions`` say how the
#: historical day is put onto the generated frames' grid; ``match_window`` says
#: which stretch of the day is scored; ``plots`` is False, True, or a list of
#: plot ids.
_EXTRA_FIELDS = ("lob", "resample_method", "sessions", "match_window", "plots")

#: How the historical day can be put onto the generated grid in lob mode.
RESAMPLE_METHODS = ("last", "pulseflow")


def _frame_to_parquet(entry, index: int):
    """Normalise one simulated run to ``(filename, parquet bytes)``.

    Accepts a path, a ``(filename, bytes)`` pair, or a polars / pandas
    DataFrame, which is written to parquet in memory. The frame must be pulse
    format -- the same shape the engine writes to ``sim_data.parquet`` -- which
    the server validates; sending something else fails there, not here.
    """
    import io

    if isinstance(entry, tuple):
        return entry

    # Duck-typed rather than imported: polars is a dependency of the SDK but
    # pandas is not, and importing pandas to test for it would make it one.
    # Checking both by attribute keeps the two paths symmetrical.
    writer = getattr(entry, "write_parquet", None)      # polars
    if writer is not None:
        buf = io.BytesIO()
        writer(buf)
        return f"sim_{index}.parquet", buf.getvalue()

    writer = getattr(entry, "to_parquet", None)          # pandas
    if writer is not None:
        buf = io.BytesIO()
        writer(buf, index=False)
        return f"sim_{index}.parquet", buf.getvalue()

    path = Path(entry)
    return path.name, path.read_bytes()


def _materialise(sims):
    """A mapping's group values as lists; anything else as it came.

    Strings and non-iterables are left for :func:`_check_groups` to reject
    with its own message.
    """
    if not isinstance(sims, dict):
        return sims
    return {
        name: list(runs)
        if isinstance(runs, Iterable) and not isinstance(runs, (str, bytes))
        else runs
        for name, runs in sims.items()
    }


def _count(sims) -> int:
    """How many runs this argument names, mapping or list."""
    if sims is None:
        return 0
    if isinstance(sims, dict):
        return sum(len(list(v)) for v in sims.values())
    return len(sims)


def _check_groups(sims, name: str) -> None:
    """Every group's value is a list of runs, and a bare string is not one.

    ``{"fm": "one.parquet"}`` is the natural thing to write for a group of
    one. A string is iterable, so it used to count the path's characters as
    runs and fail on the total — a number the caller never wrote.
    """
    if not isinstance(sims, dict):
        return
    for group, runs in sims.items():
        if isinstance(runs, (str, bytes)):
            raise ValueError(
                f"{name}[{group!r}] must be a list of runs, not a "
                f"single {type(runs).__name__} — write [{runs!r}]"
            )
        if not isinstance(runs, Iterable):
            raise ValueError(
                f"{name}[{group!r}] must be a list of runs, not "
                f"{type(runs).__name__}"
            )


def _flatten(sims, *, offset: int, unnamed):
    """``(flat runs, {name: [indices]} | None)``, indices starting at offset.

    A job may draw from two sources at once: the uploaded files take the first
    slots and the platform runs follow, so the second source's indices start
    past the first. ``unnamed`` names a bare list so it can be a population
    beside a named one; None leaves it ungrouped, as a single-source job has
    always been.
    """
    if isinstance(sims, dict):
        flat, groups, at = [], {}, offset
        for name, runs in sims.items():
            runs = list(runs)
            if not runs:
                raise ValueError(f"Group {name!r} has no simulations")
            groups[name] = list(range(at, at + len(runs)))
            at += len(runs)
            flat.extend(runs)
        return flat, groups
    flat = list(sims)
    if unnamed is None:
        return flat, None
    return flat, {unnamed: list(range(offset, offset + len(flat)))}


def _build_config(n_levels, **flags) -> dict:
    """The validation config as the API expects it.

    Flags left as ``None`` are omitted rather than sent as null: the API reads
    absence as "use my tier's default", and an explicit null would not do that.
    """
    config = {"n_levels": n_levels}
    for name in _AREA_FLAGS + _EXTRA_FIELDS:
        value = flags.get(name)
        if value is not None:
            config[name] = value

    unknown = set(flags) - set(_AREA_FLAGS) - set(_EXTRA_FIELDS)
    if unknown:
        raise ValueError(
            f"Unknown validation option(s): {sorted(unknown)}. "
            f"Valid: {sorted(_AREA_FLAGS + _EXTRA_FIELDS)}"
        )
    return config


def _save_plots(result: dict, plot_dir=None) -> list:
    """Write the returned figures to disk and return the paths written.

    The API sends rendered plots base64-encoded in the response. Left to
    itself that is bytes you cannot look at, so when plots were asked for they
    are written out: to ``plot_dir`` when given, otherwise the current
    directory. The directory is created if it does not exist.
    """
    import base64

    target = Path(plot_dir) if plot_dir is not None else Path.cwd()
    target.mkdir(parents=True, exist_ok=True)

    written = []
    for category, entries in (result.get("plots") or {}).items():
        for entry in entries or []:
            content = entry.get("content_base64")
            if not content:
                continue
            path = target / f"{entry.get('name') or category}.png"
            path.write_bytes(base64.b64decode(content))
            written.append(str(path))
    return written


class ValidationResource:
    """Score simulated market data against a real historical day.

    Reached as ``client.validation``. A job compares one or more simulated runs
    — either platform ``sim_ids`` or your own uploaded frames — against the
    real day for the same instrument, and reports distances, distribution
    overlaps, stylised-fact verdicts and FID/MIND scores.

    Jobs are asynchronous: :meth:`run` returns a ``job_id`` and :meth:`get_job`
    is polled until it is terminal. A validation of a real day takes minutes.

    Examples
    --------
    >>> import time
    >>> job = client.validation.run(
    ...     symbol="BARC", date="2025-09-02",
    ...     provider="bmll", exchange="lse",
    ...     sim_ids=["sim_abc", "sim_def"],
    ...     plots=True,
    ... )
    >>> while True:
    ...     result = client.validation.get_job(job["job_id"], plot_dir="figures/")
    ...     if result["status"] in ("completed", "failed"):
    ...         break
    ...     time.sleep(30)
    >>> result["distances"]
    """

    def __init__(self, client):
        self._client = client

    def run(
        self,
        symbol: str,
        date: str,
        provider: str,
        exchange: str,
        *,
        sim_ids=None,
        sim_files=None,
        statistical=None,
        stylised_facts=None,
        impact=None,
        volume_correlation=None,
        fid=None,
        mind=None,
        lob=None,
        resample_method=None,
        sessions=None,
        match_window=None,
        reference_sim_id=None,
        reference_file=None,
        n_levels: int = 10,
        plots=None,
    ) -> dict:
        """Submit a validation job.

        Returns as soon as the job is accepted. Poll :meth:`get_job` for
        status and, once it is complete, the result — a validation of a real
        day takes minutes, which is far too long to hold a request open.

        Parameters
        ----------
        symbol : str
            Trading symbol, e.g. ``"BARC"`` or ``"700.HK"``.
        date : str
            Calibration date, ``"YYYY-MM-DD"``. The historical day compared
            against.
        provider : str
            Data provider, ``"bmll"`` or ``"omd"``. Required: the same symbol
            exists under both with different dates and tick sizes, so
            ``(symbol, provider, exchange)`` is the identity, not the symbol.
        exchange : str
            Exchange, e.g. ``"lse"`` or ``"hkex_securities"``. The tick size
            is read off the historical day for this instrument rather than
            passed in; ``metadata["ticksize"]`` reports the value used and
            ``metadata["ticksize_source"]`` where it came from.
        sim_ids : list of str or dict, optional
            Platform simulation IDs, 1 to 25. A flat list is one unnamed
            population. A mapping — ``{"fm": [...], "abm": [...]}`` — compares
            the named populations: distances, distributions, verdicts and
            FID/MIND scores come back keyed by name, and the summary figures
            draw one series per name instead of averaging them together.
        sim_files : list or dict, optional
            Your own simulated runs: paths, ``(filename, bytes)`` pairs, or
            polars / pandas DataFrames in pulse format. Grouped the same way
            as ``sim_ids``. The historical side is fetched for you.

            At least one of ``sim_ids`` and ``sim_files`` is required, and
            both together is allowed — your own model against platform runs,
            on one set of figures. 25 runs in total across the two. With both
            present each source is a population of its own, so a bare list
            gets a name rather than merging into whatever else is there:

            =========================== ==============================
            passed                      populations
            =========================== ==============================
            files mapping + ids list    its names, plus ``platform``
            files list + ids mapping    ``uploaded``, plus its names
            both lists                  ``uploaded`` and ``platform``
            both mappings               their own names
            either one alone            exactly as before
            =========================== ==============================

            Every population is pooled and averaged, and drawn as its own
            radar polygon, verdict-grid column and correlation heatmap.
        statistical, stylised_facts, impact, volume_correlation, fid, mind : bool, optional
            Whether to run each area. ``None`` leaves it at the server's
            default, which is on for every area and every tier; pass
            ``False`` to skip one (``impact`` is the slowest).
        lob : bool, optional
            The frames are L2 snapshots. Anything needing the message stream
            is skipped, with the reason reported in
            ``metadata["areas_skipped"]``. The historical day is resampled
            onto your generated frames' own grid, read off them (e.g. one
            second); event-level frames are left as they are.
        resample_method : {"last", "pulseflow"}, optional
            How the historical day is put onto that grid in lob mode.
            ``"last"`` (the default when unset) keeps the last event in each
            interval. ``"pulseflow"`` reproduces PulseFLOW's training-data
            preprocessing exactly — the first event per interval on a fixed
            session grid, forward-filled to the session edges, sizes clipped
            at each session's 99th percentile — so a PulseFLOW run is scored
            against the data it was trained on. Needs ``sessions``.
        sessions : list of [start_h, start_m, end_h, end_m], optional
            The model's trading sessions, for ``resample_method="pulseflow"``
            only; the end is exclusive. ``[[8, 0, 16, 30]]`` for LSE
            continuous trading, ``[[9, 30, 12, 0], [13, 0, 16, 0]]`` for
            HKEX.
        match_window : bool or [str, str], optional
            Which stretch of the trading day is scored, matched on time of
            day (the generated frames need not carry the historical date).

            - ``None`` or ``True`` (the default): the historical day is cut
              to the runs' own span, from
              the earliest generated timestamp to the latest across every
              run. Use it for a run shorter than the day, such as a
              30-minute foundation-model rollout, which would otherwise be
              compared with an opening, lunch and close it never simulated.
            - ``False``: the whole historical day.
            - ``[start, end]``: both the historical day and every run are cut
              to that interval, ends inclusive. Each end is ``"HH:MM"``,
              ``"HH:MM:SS"``, ``"HH:MM:SS.fff"`` or an ISO timestamp whose
              time part is used, on the data's own clock with no timezone,
              e.g. ``["10:00", "10:30"]``.

            ``metadata["historical_window"]`` in the result reports what was
            applied: ``mode`` (``"off"``, ``"simulation"`` or
            ``"interval"``), ``start``, ``end`` and the row counts before and
            after. Against the historical day only: with a reference the two
            sides are compared whole.
        reference_sim_id : str, optional
            A platform simulation to measure the runs against in place of the
            historical day.
        reference_file : path, ``(filename, bytes)`` or DataFrame, optional
            Your own parquet to measure the runs against in place of the
            historical day, in pulse format. At most one of
            ``reference_sim_id`` and ``reference_file``; neither counts toward
            the 25 runs. The two sides are compared whole, as they came.
        n_levels : int, default 10
            Book levels to measure over.
        plots : bool or list of str, optional
            ``None`` or ``False`` draws nothing, ``True`` draws every figure
            the enabled areas can draw, and a list draws just those ids.
            An area switched off draws nothing either way. Rendered
            server-side; :meth:`get_job` writes them to disk. The ids are

            - ``statistical.radar`` — the distance spider, one polygon per
              population
            - ``statistical.distribution`` — every metric's KDE;
              ``statistical.distribution.{metric}`` for one, e.g. ``.spread``
            - ``stylised_facts.overall`` — the verdict table
            - ``stylised_facts.fact`` — every fact;
              ``stylised_facts.fact.{name}`` for one, e.g. ``.heavy_tails``
            - ``impact.response`` — impact response by event type
            - ``impact.event`` — every event type; ``impact.event.{type}``
              for one
            - ``volume_correlation.levels``, ``volume_correlation.changes``,
              or ``volume_correlation.overall`` for both

        Returns
        -------
        dict
            ``{"job_id": str, "status": str, "message": str}``. Pass the
            job_id to :meth:`get_job`.

        Raises
        ------
        ValueError
            If neither ``sim_ids`` nor ``sim_files`` is given, either is
            empty, more than 25 runs are passed in total, ``n_levels`` is
            below 1, ``resample_method`` is not one of
            ``RESAMPLE_METHODS``, ``"pulseflow"`` comes without ``sessions``
            (or ``sessions`` without it), ``match_window`` is not a bool
            or a two-item list, or both ``reference_sim_id`` and
            ``reference_file`` are given. Also raised when a named population
            maps to a single string or a non-iterable instead of a list of
            runs, and when the API accepts the request but returns no
            ``job_id``.
        PulseAPIError
            403 on the free tier. 422 when the API rejects the config — an
            unreadable ``match_window`` interval or one that ends before it
            starts, for example. 400 for a malformed upload or a ``sim_id``
            that is not provider-qualified when ``provider`` and ``exchange``
            cannot be read from it.

        See Also
        --------
        get_job_status : Poll the job without fetching its result.
        get_job : The result once the job completes.
        list_jobs : Earlier validation jobs.

        Notes
        -----
        The request is accepted before anything is loaded. A historical day
        that has no data, an unknown ``sim_id``, or a ``match_window``
        interval that holds no rows of the day or of a run, all surface later
        as ``status: "failed"`` with the reason in ``error``, not as an
        exception here.

        Examples
        --------
        Platform simulations against the real day:

        >>> job = client.validation.run(
        ...     symbol="BARC",
        ...     date="2025-09-02",
        ...     provider="bmll",
        ...     exchange="lse",
        ...     sim_ids=["sim_abc", "sim_def"],
        ... )
        >>> job["job_id"]
        'val_01H...'

        Two named populations, compared against each other and the real day:

        >>> job = client.validation.run(
        ...     symbol="BARC", date="2025-09-02",
        ...     provider="bmll", exchange="lse",
        ...     sim_ids={"fm": ["sim_abc"], "abm": ["sim_def", "sim_ghi"]},
        ... )

        Your own frames, with only the areas you want and selected figures:

        >>> job = client.validation.run(
        ...     symbol="BARC", date="2025-09-02",
        ...     provider="bmll", exchange="lse",
        ...     sim_files=[my_dataframe],
        ...     statistical=True,
        ...     stylised_facts=True,
        ...     impact=False,
        ...     plots=["statistical.radar", "stylised_facts.overall"],
        ... )

        A 30-minute run scored against the same 30 minutes of the real day,
        or both sides on an interval of your choosing:

        >>> job = client.validation.run(
        ...     symbol="BARC", date="2025-09-02",
        ...     provider="bmll", exchange="lse",
        ...     sim_ids=["sim_abc"],
        ...     match_window=True,
        ... )
        >>> job = client.validation.run(
        ...     symbol="BARC", date="2025-09-02",
        ...     provider="bmll", exchange="lse",
        ...     sim_ids=["sim_abc"],
        ...     match_window=["10:00", "10:30"],
        ... )

        A PulseFLOW run on its one-second grid, scored against the historical
        day downsampled exactly as PulseFLOW's training data was:

        >>> job = client.validation.run(
        ...     symbol="BARC", date="2025-09-02",
        ...     provider="bmll", exchange="lse",
        ...     sim_files=["pulseflow_sample.parquet"],
        ...     lob=True,
        ...     resample_method="pulseflow",
        ...     sessions=[[8, 0, 16, 30]],
        ... )

        One rollout against another, both whole:

        >>> job = client.validation.run(
        ...     symbol="BARC", date="2025-09-02",
        ...     provider="bmll", exchange="lse",
        ...     reference_sim_id="sim_abc",
        ...     sim_ids=["sim_def"],
        ... )
        """
        if sim_ids is None and sim_files is None:
            raise ValueError("Pass sim_ids, sim_files, or both")
        # Read every group once, up front: a generator passed as a group's
        # runs used to be exhausted by the count and then sent empty.
        sim_ids = _materialise(sim_ids)
        sim_files = _materialise(sim_files)
        if sim_ids is not None and not sim_ids:
            raise ValueError("sim_ids must not be empty")
        if sim_files is not None and not sim_files:
            raise ValueError("sim_files must not be empty")
        _check_groups(sim_files, "sim_files")
        _check_groups(sim_ids, "sim_ids")
        if _count(sim_files) + _count(sim_ids) > MAX_SIM_FILES:
            raise ValueError(
                f"Maximum {MAX_SIM_FILES} simulations per validation job, "
                "sim_files and sim_ids together"
            )
        if n_levels < 1:
            raise ValueError("n_levels must be at least 1")
        if reference_sim_id is not None and reference_file is not None:
            raise ValueError("Pass reference_sim_id or reference_file, not both")
        if resample_method is not None and resample_method not in RESAMPLE_METHODS:
            raise ValueError(f"resample_method must be one of {RESAMPLE_METHODS}")
        if resample_method == "pulseflow" and not sessions:
            raise ValueError(
                "resample_method='pulseflow' needs sessions, e.g. [[8, 0, 16, 30]]"
            )
        if sessions and resample_method != "pulseflow":
            raise ValueError("sessions only applies with resample_method='pulseflow'")
        if match_window is not None and not isinstance(match_window, bool):
            # The interval itself is read by the API, which answers a bad one
            # with a 422 naming it; only the shape is checked here.
            if not isinstance(match_window, (list, tuple)) or len(match_window) != 2:
                raise ValueError("match_window must be True, False or [start, end]")
            match_window = [str(end) for end in match_window]

        config = _build_config(
            n_levels,
            statistical=statistical,
            stylised_facts=stylised_facts,
            impact=impact,
            volume_correlation=volume_correlation,
            fid=fid,
            mind=mind,
            lob=lob,
            resample_method=resample_method,
            sessions=sessions,
            match_window=match_window,
            plots=plots,
        )

        # Platform runs alone go as JSON; anything with files of your own
        # goes multipart, because bytes cannot travel in the JSON body. The
        # upload endpoint takes sim_ids too, so a mixed job is one request.
        if sim_files is None and reference_file is None:
            body = {
                "symbol": symbol,
                "date": date,
                "provider": provider,
                "exchange": exchange,
                "sim_ids": (
                    {k: list(v) for k, v in sim_ids.items()}
                    if isinstance(sim_ids, dict)
                    else list(sim_ids)
                ),
                "config": config,
            }
            if reference_sim_id is not None:
                body["reference_sim_id"] = reference_sim_id
            submitted = self._client._request("POST", RUN_PATH, json=body)
        else:
            # The uploads take the first slots of the combined run list and
            # the platform runs follow. Only the uploads' own grouping is sent:
            # the server offsets the platform runs past the files and names a
            # bare list on either side, so the offset has one implementation
            # rather than two that can disagree.
            flat, groups = _flatten(sim_files or [], offset=0, unnamed=None)

            # Three-tuple parts: the content type matters to the server's
            # multipart parser, so it is sent explicitly.
            files = [
                ("sim_files", (*_frame_to_parquet(entry, i), "application/octet-stream"))
                for i, entry in enumerate(flat)
            ]
            # The reference rides as its own part, never as one of the runs.
            if reference_file is not None:
                files.append(
                    (
                        "reference_file",
                        (
                            *_frame_to_parquet(reference_file, 0),
                            "application/octet-stream",
                        ),
                    )
                )
            # Multipart has no nesting, so the grouping rides in the config
            # and the ids in a JSON string field.
            if groups:
                config = {**config, "sim_groups": groups}
            data = {
                "symbol": symbol,
                "date": date,
                "provider": provider,
                "exchange": exchange,
                "config": json.dumps(config),
            }
            if sim_ids is not None:
                data["sim_ids"] = json.dumps(
                    {k: list(v) for k, v in sim_ids.items()}
                    if isinstance(sim_ids, dict)
                    else list(sim_ids)
                )
            if reference_sim_id is not None:
                data["reference_sim_id"] = reference_sim_id
            submitted = self._client._request(
                "POST", UPLOAD_PATH, files=files, data=data
            )

        if not (submitted or {}).get("job_id"):
            raise ValueError(f"Validation API returned no job_id: {submitted}")
        return submitted


    def get_job(self, job_id: str, plot_dir=None) -> dict:
        """Fetch a validation job's status, and its result once it is done.

        The result is large, so poll :meth:`get_job_status` until
        ``is_complete`` and call this once. Calling it before then is safe and
        returns the status alone.

        Parameters
        ----------
        job_id : str
            From :meth:`run`.
        plot_dir : str or Path, optional
            Where to write any figures the job rendered. Defaults to the
            current directory; created if it does not exist. Only has an
            effect once the job is complete and only if ``plots`` was set on
            the run. The paths written come back in ``plot_paths``.

        Returns
        -------
        dict
            ``job_id``, ``status``, ``symbol``, ``date``, ``created_at``,
            ``completed_at`` and, once complete: ``metadata``, ``distances``,
            ``distributions``, ``impact_response``, ``stylised_facts``,
            ``stylised_fact_verdicts``, ``volume_correlation``,
            ``fid_scores``, ``mind_scores`` — enough to rebuild every figure —
            plus ``plot_paths`` when figures were written.

            ``fid_scores`` and ``mind_scores`` are a list of float or None,
            one per run in submission order (None where a run could not be
            embedded). For a job over named populations they are instead a
            dict of population name to such a list.

            ``impact_response_error`` is ``"ExcType: message"`` when the
            impact pass was asked for but failed, None otherwise.

            ``plots`` stays in the returned dict as the API sent it:
            ``{category: [{"id", "name", "content_base64"}, ...]}``, the
            figures still base64-encoded. Writing them to disk does not
            remove them.

            ``errors`` is ``{area: "ExcType: message"}`` for every area that
            was asked for but failed, or None when all of them ran. A
            completed job can carry it: one area failing does not fail the
            job, so check it before reading a missing payload as "nothing
            computed". ``error`` is the reason a whole job failed.

            ``distributions`` and ``stylised_facts`` carry historical series
            and are None unless the key's tier includes historical output.
            ``metadata["historical_window"]`` says which stretch of the
            historical day the runs were scored against: a run covering part
            of the day is compared with the same time of day, not the whole
            day.

        Raises
        ------
        PulseAPIError
            If ``job_id`` is unknown or belongs to another account — status
            404; 403 if the key is not pro or demo tier.

        See Also
        --------
        run : Submit a validation job.
        get_job_status : Poll without fetching the result.

        Examples
        --------
        >>> job_id = client.validation.list_jobs(limit=1)["jobs"][0]["job_id"]
        >>> result = client.validation.get_job(job_id)
        >>> result["status"]
        'running'

        Poll to completion, writing any figures into a directory:

        >>> import time
        >>> while not client.validation.get_job_status(job_id)["is_complete"]:
        ...     time.sleep(30)
        >>> result = client.validation.get_job(job_id, plot_dir="figures/")
        >>> if result.get("errors"):
        ...     print("areas that failed:", result["errors"])
        >>> print(result["plot_paths"])
        ['figures/l1_distance_700.HK_2025-09-02.png', 'figures/wasserstein_distance_700.HK_2025-09-02.png']

        Each file is named after the figure's ``name``, not its plot id;
        match a figure to the id you asked for through ``plots``:

        >>> for category, figures in result["plots"].items():
        ...     for fig in figures:
        ...         print(fig["id"], "->", fig["name"] + ".png")

        With named populations, the scores come back keyed by name, one
        score per run:

        >>> result["fid_scores"]
        {'fm': [0.142, 0.151], 'abm': [0.318, None]}
        """
        job = self._client._request("GET", f"{JOBS_PATH}/{job_id}")
        # The API always sends a plots object, one key per category, empty
        # until something is drawn. Testing the object itself was always true,
        # so every poll created plot_dir and returned plot_paths: [].
        plots = (job or {}).get("plots")
        if isinstance(plots, dict) and any(plots.values()):
            job["plot_paths"] = _save_plots(job, plot_dir)
        return job

    def get_job_status(self, job_id: str) -> dict:
        """Where a validation job has got to, without its result.

        The full result is large and tier-filtered, so a poll loop should ask
        this instead of :meth:`get_job` and fetch the result once, when
        ``is_complete`` turns true.

        Parameters
        ----------
        job_id : str
            A validation job handle from :meth:`run`.

        Returns
        -------
        dict
            ``{job_id, status, message, is_complete, created_at, updated_at}``.
            ``status`` is one of pending / running / completed / failed, and
            only the last two are terminal — which is what ``is_complete``
            says, so a caller need not keep that list itself.

        Raises
        ------
        PulseAPIError
            If the job does not exist or belongs to another account — status
            404; 403 if the key is not pro or demo tier.

        See Also
        --------
        get_job : The result once the job completes.
        run : Submit a validation job.

        Examples
        --------
        >>> import time
        >>> job_id = client.validation.list_jobs(limit=1)["jobs"][0]["job_id"]
        >>> while not client.validation.get_job_status(job_id)["is_complete"]:
        ...     time.sleep(30)
        >>> result = client.validation.get_job(job_id, plot_dir="figures/")
        """
        return self._client._request("GET", f"{JOBS_PATH}/{job_id}/status")

    def list_jobs(self, limit: int = 50, offset: int = 0) -> dict:
        """List your validation jobs, newest first.

        Parameters
        ----------
        limit : int, default 50
            Maximum number of jobs to return. Capped at 200 by the API.
        offset : int, default 0
            Jobs to skip before this page, for paging through more than
            ``limit`` of them.

        Returns
        -------
        dict
            ``{total, limit, offset, jobs}``. ``jobs`` is the page, newest
            first; ``total`` is your full job count rather than the page size,
            so a caller can tell whether more pages exist. Each job is the
            stored job record without its result: ``job_id``, ``status`` and
            timestamps at the top level, and the submitted request under
            ``params`` (so ``job["params"]["symbol"]``, not
            ``job["symbol"]``).

        Raises
        ------
        PulseAPIError
            If the key is not pro or demo tier (403), ``limit`` is outside
            1-200 or ``offset`` is negative (422), or the key is invalid,
            revoked or expired (401).

        See Also
        --------
        get_job : One job's result.
        run : Submit a validation job.

        Examples
        --------
        >>> listing = client.validation.list_jobs(limit=10)
        >>> for job in listing["jobs"]:
        ...     params = job.get("params") or {}
        ...     print(job["job_id"], job["status"], params.get("symbol"), params.get("date"))

        Find the most recent completed job and read it back:

        >>> done = [j for j in listing["jobs"] if j["status"] == "completed"]
        >>> newest = done[0]
        >>> result = client.validation.get_job(newest["job_id"])

        Page through the rest:

        >>> seen = len(listing["jobs"])
        >>> while seen < listing["total"]:
        ...     page = client.validation.list_jobs(limit=10, offset=seen)
        ...     seen += len(page["jobs"])
        """
        return self._client._request(
            "GET", JOBS_PATH, params={"limit": limit, "offset": offset}
        )
