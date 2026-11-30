"""Live FIX sessions, and what you have run over FIX.

A live session is an ordinary simulation job that you trade into over FIX
and watch on the binary feeds. :meth:`FixResource.run` opens one and returns
its FIX and feed endpoints with credentials for this session only; you then
connect with your own FIX engine (FIX 5.0 SP2 over FIXT.1.1; FIX 4.4 is not
accepted) and feed handler. Start, pace and stop it from here, and read its
results back through ``client.simulation`` like any other job.

Runs are written by the venue rather than by the client, because the venue is
what knows the session, the account and the start parameters. Only the shape of
a run is kept -- symbol, date, scenario, speed, horizon. No orders, no
schedules, no fills: that is your strategy, and it is not ours to store.
"""

from datetime import datetime

from simudyne.resources.simulation import run_payload

FIX_PATH = "/fix"
USAGE_PATH = "/fix/usage"


class FixResource:
    """Live FIX sessions, and usage records for simulations run over FIX.

    Reached as ``client.fix``. The session itself is raw-TCP FIX 5.0 SP2 over
    FIXT.1.1 and is not driven from this SDK: you connect to it with your own
    FIX engine, using the credentials :meth:`run` returns.

    Examples
    --------
    >>> s = client.fix.run(symbol="700.HK", cal_date="2025-09-02",
    ...                    provider="omd", exchange="hkex_securities", speed=2)
    >>> s["fix"]["host"], s["fix"]["port"], s["fix"]["sender_comp_id"]
    >>> client.fix.start(s["job_id"])
    >>> usage = client.fix.usage()
    >>> print(usage["total_runs"], "runs,", usage["simulated_seconds"], "s")
    """

    def __init__(self, client):
        self._client = client

    def run(self, speed: float = 1, latency_us: int = 0, start: str = "manual",
            start_at=None, horizon_s: float = 600, **run_kwargs):
        """Open a live FIX session on one simulation run. Requires pro tier.

        Parameters
        ----------
        **run_kwargs
            Everything :meth:`~simudyne.resources.simulation.SimulationResource.run`
            takes (``symbol``, ``cal_date``, ``provider``, ``exchange``,
            ``scenario``, ``seed``, ...), checked the same way. A session is
            one agent-based run: ``n_runs`` above 1 or ``engine="fm"`` is a 422.
        speed : float, default 1
            Sim seconds per wall-clock second; > 0.
        latency_us : int, default 0
            Delay applied to each of your orders, microseconds of sim time.
        start : {'manual', 'on_logon'}, default 'manual'
            ``"manual"`` waits for :meth:`start`; ``"on_logon"`` starts on
            your first accepted FIX logon.
        start_at : str or datetime, optional
            ISO-8601 UTC instant to start at. A naive datetime is read as UTC.
        horizon_s : float, default 600
            Seconds of continuous trading to simulate.

        Returns
        -------
        dict
            The session: ``job_id``, ``sim_id``, ``baseline_sim_id``,
            ``status`` (``"pending"``), ``fix`` (``host``, ``port``,
            ``sender_comp_id``, ``target_comp_id``, ``password``) and ``feed``
            (``host``, ``port``, ``logins``: one ``{username, password}`` per
            stream, ITCH, MITCH, GTPMBO and GTPMBP). A session not started
            within 10 minutes is cancelled.
        """
        payload = run_payload(**run_kwargs)
        payload.update({"speed": speed, "latency_us": latency_us,
                        "start": start, "horizon_s": horizon_s})
        if start_at is not None:
            payload["start_at"] = (start_at.isoformat()
                                   if isinstance(start_at, datetime) else start_at)
        return self._client._request("POST", f"{FIX_PATH}/run", json=payload)

    def start(self, job_id: str):
        """Start a pending session's market. Returns ``{job_id, status}``;
        a 409 unless the session is pending."""
        return self._client._request("POST", f"{FIX_PATH}/{job_id}/start")

    def set_speed(self, job_id: str, speed: float):
        """Change a session's speed (sim seconds per wall-clock second).
        Returns ``{job_id, speed}``; a 409 unless pending or open."""
        return self._client._request("POST", f"{FIX_PATH}/{job_id}/speed",
                                     json={"speed": speed})

    def stop(self, job_id: str):
        """Stop a session, pending or running. Returns ``{job_id, status}``."""
        return self._client._request("POST", f"{FIX_PATH}/{job_id}/stop")

    def get_status(self, job_id: str):
        """A session's state: ``{job_id, sim_id, baseline_sim_id, status,
        speed}``, status one of pending, open, closed, done, cancelled or
        failed. Its results are read through ``client.simulation`` with
        ``sim_id`` once it is done."""
        return self._client._request("GET", f"{FIX_PATH}/{job_id}")

    def usage(self, user_id: str = None):
        """Simulations you have started over FIX, and how many times.

        Parameters
        ----------
        user_id : str, optional
            Another account to read, which requires an admin key. Omit it
            for your own usage — or, with an admin key, for estate-wide
            totals across every account. An unknown ``user_id`` is not an
            error: it returns an empty summary.

        Returns
        -------
        dict
            Usage summary containing:

            - user_id (str or None): the account summarised; None for an
              admin's estate-wide totals
            - total_runs (int): FIX sessions recorded
            - simulated_seconds (float): total horizon across those runs
            - by_symbol / by_scenario / by_cal_date (dict): run counts
            - runs (list of dict): one ``{symbol, cal_date, scenario, runs}``
              per distinct combination, most-run first
            - last_run_at (str or None): when the most recent one started,
              None if nothing has been run
            - truncated (bool): True if the history hit the server's cap
              of 5,000 runs, in which case only the newest 5,000 are counted

        Raises
        ------
        PulseAPIError
            If ``user_id`` names another account and the key is not an admin
            key (403), or the key is invalid, revoked or expired (401).

        See Also
        --------
        simudyne.resources.fm.FmResource.live : Start a live FIX-compatible stream.

        Examples
        --------
        >>> usage = client.fix.usage()
        >>> print(f"{usage['total_runs']} FIX runs")
        >>> runs = usage["runs"]
        >>> for run in runs[:5]:
        ...     print(f"  {run['symbol']} {run['cal_date']} "
        ...           f"{run['scenario']}: {run['runs']}x")

        Read another account, which needs an admin key:

        >>> client.fix.usage(user_id="usr_01H...")

        With an admin key and no ``user_id``, the whole estate:

        >>> estate = client.fix.usage()
        >>> estate["user_id"] is None
        True
        """
        params = {"user_id": user_id} if user_id else None
        return self._client._request("GET", USAGE_PATH, params=params)
