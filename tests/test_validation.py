"""Tests for the validation resource.

No network: the client's ``_request`` is replaced with a recorder, so these
assert the exact payload the API receives and the exact result handed back.

The surface is one call — ``run`` submits, waits and returns the finished
result — so most of what is worth pinning is what it sends, what it refuses to
send, and what it does with the response.
"""

import base64
import json

import pytest

from simudyne.resources.validation import MAX_SIM_FILES, ValidationResource


class FakeClient:
    """Records calls and replays queued responses."""

    def __init__(self, responses=None):
        self.calls = []
        self._responses = list(responses or [])

    def _request(self, method, path, **kwargs):
        self.calls.append((method, path, kwargs))
        return self._responses.pop(0) if self._responses else {}


SIM_IDS = ["omd:hkex_securities:700.HK:2025-12-22:abc:normal:baseline:0000"]
IDENTITY = dict(symbol="700.HK", date="2025-12-22", provider="omd",
                exchange="hkex_securities")

PNG = base64.b64encode(b"\x89PNG\r\n\x1a\nfake").decode()


def _run(responses, **kwargs):
    client = FakeClient(responses)
    result = ValidationResource(client).run(
        sim_ids=SIM_IDS, **{**IDENTITY, **kwargs}
    )
    return client, result


def _done(**extra):
    return {"job_id": "v1", "status": "completed", **extra}


class TestIdentityIsRequired:
    """The same symbol exists under two providers with different tick sizes,
    so the symbol alone never identified an instrument."""

    @pytest.mark.parametrize("missing", ["symbol", "date", "provider", "exchange"])
    def test_every_identity_field_is_required(self, missing):
        kwargs = {k: v for k, v in IDENTITY.items() if k != missing}
        with pytest.raises(TypeError):
            ValidationResource(FakeClient()).run(sim_ids=SIM_IDS, **kwargs)


class TestWhatToValidate:
    def test_sim_ids_go_as_json(self):
        client, _ = _run([{"job_id": "v1"}])
        method, path, kwargs = client.calls[0]
        assert (method, path) == ("POST", "/validation/run")
        assert kwargs["json"]["sim_ids"] == SIM_IDS
        assert kwargs["json"]["provider"] == "omd"

    def test_sim_files_go_as_multipart_to_the_upload_route(self):
        client = FakeClient([{"job_id": "v1"}])
        ValidationResource(client).run(
            sim_files=[("a.parquet", b"x"), ("b.parquet", b"y")], **IDENTITY
        )
        method, path, kwargs = client.calls[0]
        assert (method, path) == ("POST", "/validation/run/upload")
        assert len(kwargs["files"]) == 2
        assert json.loads(kwargs["data"]["config"])["n_levels"] == 10

    @pytest.mark.parametrize(
        "kwargs,match",
        [
            ({}, "Pass sim_ids, sim_files, or both"),
            ({"sim_ids": []}, "must not be empty"),
            ({"sim_ids": SIM_IDS * (MAX_SIM_FILES + 1)}, "Maximum 25"),
            ({"sim_ids": SIM_IDS, "n_levels": 0}, "at least 1"),
        ],
    )
    def test_bad_input_is_refused_before_any_request(self, kwargs, match):
        client = FakeClient()
        with pytest.raises(ValueError, match=match):
            ValidationResource(client).run(**{**IDENTITY, **kwargs})
        assert client.calls == []


class TestMetricFlags:
    def test_unset_flags_are_omitted_so_the_tier_default_applies(self):
        client, _ = _run([{"job_id": "v1"}])
        config = client.calls[0][2]["json"]["config"]
        # Sending these as null would override the server-side tier default.
        for flag in ("statistical", "stylised_facts", "impact",
                     "volume_correlation", "fid", "mind"):
            assert flag not in config, f"{flag} must be omitted when unset"
        assert config == {"n_levels": 10}

    @pytest.mark.parametrize(
        "flag,value",
        [("statistical", False), ("stylised_facts", True), ("impact", False),
         ("volume_correlation", True), ("fid", False), ("mind", True),
         ("lob", True), ("resample_method", "last"),
         ("match_window", True), ("match_window", False),
         ("match_window", ["10:00", "10:30"]),
         ("plots", ["statistical.radar"])],
    )
    def test_explicit_options_are_forwarded(self, flag, value):
        client, _ = _run([{"job_id": "v1"}], **{flag: value})
        assert client.calls[0][2]["json"]["config"][flag] == value

    def test_pulseflow_resampling_is_forwarded_with_its_sessions(self):
        client, _ = _run([{"job_id": "v1"}], lob=True, resample_method="pulseflow",
                         sessions=[[8, 0, 16, 30]])
        config = client.calls[0][2]["json"]["config"]
        assert config["resample_method"] == "pulseflow"
        assert config["sessions"] == [[8, 0, 16, 30]]

    @pytest.mark.parametrize(
        "kwargs,match",
        [({"resample_method": "mean"}, "resample_method must be one of"),
         ({"resample_method": "pulseflow"}, "needs sessions"),
         ({"sessions": [[8, 0, 16, 30]]}, "only applies"),
         ({"resample_method": "last", "sessions": [[8, 0, 16, 30]]}, "only applies")],
    )
    def test_bad_resampling_is_refused_before_any_request(self, kwargs, match):
        client = FakeClient()
        with pytest.raises(ValueError, match=match):
            ValidationResource(client).run(sim_ids=SIM_IDS, **IDENTITY, **kwargs)
        assert client.calls == []

    def test_a_match_window_tuple_is_sent_as_a_list(self):
        client, _ = _run([{"job_id": "v1"}], match_window=("10:00", "10:30:15"))
        assert client.calls[0][2]["json"]["config"]["match_window"] == [
            "10:00", "10:30:15"]

    @pytest.mark.parametrize("value", [["10:00"], "10:00-10:30", 5])
    def test_a_malformed_match_window_is_refused_before_any_request(self, value):
        client = FakeClient()
        with pytest.raises(ValueError, match="match_window"):
            ValidationResource(client).run(sim_ids=SIM_IDS, **IDENTITY,
                                           match_window=value)
        assert client.calls == []

    def test_the_old_grid_options_are_gone(self):
        """Replaced by resample_method: in lob mode the grid is read off the
        generated frames."""
        for dead in ("sample_period", "match_generated_sample"):
            with pytest.raises(TypeError):
                ValidationResource(FakeClient()).run(
                    sim_ids=SIM_IDS, **IDENTITY, **{dead: "1s"}
                )

    def test_the_legacy_aliases_are_gone(self):
        """run_* and l2_only/plot_data were two names for one thing."""
        for dead in ("run_metrics", "run_impact", "run_stylised_facts",
                     "run_inception_distances", "l2_only", "plot_data",
                     "historical_output"):
            with pytest.raises((TypeError, ValueError)):
                ValidationResource(FakeClient()).run(
                    sim_ids=SIM_IDS, **IDENTITY, **{dead: True}
                )


class TestSubmitOnly:
    """run submits and returns. A real day takes minutes, which is far too
    long to hold a request open, so status is get_job's job."""

    def test_it_returns_the_submission_without_waiting(self):
        client, result = _run([{"job_id": "v1", "status": "pending"}])
        assert result == {"job_id": "v1", "status": "pending"}
        assert [c[0] for c in client.calls] == ["POST"]

    def test_a_missing_job_id_is_an_error(self):
        with pytest.raises(ValueError, match="no job_id"):
            _run([{"detail": "nope"}])

    def test_it_does_not_poll(self):
        assert not hasattr(ValidationResource, "_await")
        import inspect

        params = inspect.signature(ValidationResource.run).parameters
        assert "poll_interval" not in params
        assert "timeout" not in params


class TestPlots:
    """Figures arrive with the result, so get_job is what writes them."""

    @staticmethod
    def _fetch(responses, **kwargs):
        client = FakeClient(responses)
        return ValidationResource(client).get_job("v1", **kwargs)

    def test_plots_requested_on_the_run_go_in_the_config(self):
        client, _ = _run([{"job_id": "v1"}], plots=["statistical.radar"])
        assert client.calls[0][2]["json"]["config"]["plots"] == ["statistical.radar"]

    def test_nothing_is_written_when_the_job_has_no_plots(self, tmp_path):
        job = self._fetch([_done()], plot_dir=str(tmp_path))
        assert "plot_paths" not in job
        assert list(tmp_path.iterdir()) == []

    def test_plots_are_written_to_plot_dir(self, tmp_path):
        target = tmp_path / "figs"
        job = self._fetch(
            [_done(plots={"distances": [{"name": "l1", "content_base64": PNG}]})],
            plot_dir=str(target),
        )
        assert job["plot_paths"] == [str(target / "l1.png")]
        assert (target / "l1.png").read_bytes().startswith(b"\x89PNG")

    def test_plot_dir_is_created_if_absent(self, tmp_path):
        target = tmp_path / "a" / "b"
        self._fetch(
            [_done(plots={"distances": [{"name": "l1", "content_base64": PNG}]})],
            plot_dir=str(target),
        )
        assert (target / "l1.png").is_file()

    def test_without_plot_dir_they_land_in_the_current_directory(self, tmp_path, monkeypatch):
        monkeypatch.chdir(tmp_path)
        job = self._fetch(
            [_done(plots={"distances": [{"name": "radar", "content_base64": PNG}]})]
        )
        assert job["plot_paths"] == [str(tmp_path / "radar.png")]
        assert (tmp_path / "radar.png").is_file()


class TestOneEntryPoint:
    def test_the_extra_run_methods_are_gone(self):
        for dead in ("run_pipeline", "run_upload", "display_plots",
                     "inception_distances"):
            assert not hasattr(ValidationResource, dead)

    def test_retrieval_still_works(self):
        client = FakeClient([{"job_id": "v1"}, {"jobs": [], "total": 0}])
        res = ValidationResource(client)
        res.get_job("v1")
        res.list_jobs(limit=5)
        assert client.calls[0][:2] == ("GET", "/validation/jobs/v1")
        assert client.calls[1][2]["params"] == {"limit": 5, "offset": 0}


class TestGetJobOnlyWritesWhatWasDrawn:
    """The API always sends a plots object with one empty list per category."""

    EMPTY = {"distributions": [], "distances": [], "impact_response": [],
             "stylised_facts": [], "volume_correlation": []}

    def test_no_figures_writes_nothing(self, tmp_path):
        target = tmp_path / "figs"
        client = FakeClient([{"job_id": "v1", "status": "running",
                              "plots": dict(self.EMPTY)}])
        job = ValidationResource(client).get_job("v1", plot_dir=target)
        assert "plot_paths" not in job
        assert not target.exists()

    def test_figures_are_written(self, tmp_path):
        plots = dict(self.EMPTY, distances=[
            {"id": "statistical.radar", "name": "radar", "content_base64": PNG}])
        client = FakeClient([{"job_id": "v1", "status": "completed", "plots": plots}])
        job = ValidationResource(client).get_job("v1", plot_dir=tmp_path)
        assert len(job["plot_paths"]) == 1


class TestGeneratorGroups:
    def test_a_generator_group_is_sent_in_full(self):
        client = FakeClient([{"job_id": "v1"}])
        ValidationResource(client).run(
            sim_ids={"abm": (i for i in SIM_IDS)}, **IDENTITY)
        assert client.calls[0][2]["json"]["sim_ids"] == {"abm": SIM_IDS}


class TestSimulatedFrameShapes:
    """sim_files takes a path, a (name, bytes) pair, or a DataFrame."""

    def _files_sent(self, entries):
        client = FakeClient([{"job_id": "v1"}])
        ValidationResource(client).run(sim_files=entries, **IDENTITY)
        return client.calls[0][2]["files"]

    def test_pair(self):
        part = self._files_sent([("a.parquet", b"x")])[0][1]
        assert part == ("a.parquet", b"x", "application/octet-stream")

    def test_path(self, tmp_path):
        p = tmp_path / "sim.parquet"
        p.write_bytes(b"data")
        part = self._files_sent([str(p)])[0][1]
        assert part == ("sim.parquet", b"data", "application/octet-stream")

    def test_each_frame_gets_its_own_name(self):
        pd = pytest.importorskip("pandas")
        frames = [pd.DataFrame({"a": [1]}), pd.DataFrame({"a": [2]})]
        names = [f[1][0] for f in self._files_sent(frames)]
        assert names == ["sim_0.parquet", "sim_1.parquet"]


class TestNamedPopulations:
    """Runs can be named so the results compare populations, not an average."""

    def test_grouped_sim_ids_go_as_a_mapping(self):
        client = FakeClient([{"job_id": "v1"}])
        ValidationResource(client).run(
            sim_ids={"fm": ["a"], "abm": ["b", "c"]}, **IDENTITY
        )
        assert client.calls[0][2]["json"]["sim_ids"] == {
            "fm": ["a"],
            "abm": ["b", "c"],
        }

    def test_the_total_is_what_is_capped(self):
        client = FakeClient()
        with pytest.raises(ValueError, match="Maximum 25"):
            ValidationResource(client).run(
                sim_ids={"a": ["x"] * 13, "b": ["y"] * 13}, **IDENTITY
            )
        assert client.calls == []

    def test_grouped_uploads_travel_flat_with_the_grouping_beside_them(self):
        """Multipart has no nesting, so the groups go in the config."""
        client = FakeClient([{"job_id": "v1"}])
        ValidationResource(client).run(
            sim_files={"fm": [("a.parquet", b"x")],
                       "abm": [("b.parquet", b"y"), ("c.parquet", b"z")]},
            **IDENTITY,
        )
        kwargs = client.calls[0][2]
        assert len(kwargs["files"]) == 3
        assert json.loads(kwargs["data"]["config"])["sim_groups"] == {
            "fm": [0], "abm": [1, 2]
        }

    def test_an_ungrouped_upload_carries_no_grouping(self):
        client = FakeClient([{"job_id": "v1"}])
        ValidationResource(client).run(
            sim_files=[("a.parquet", b"x")], **IDENTITY
        )
        assert "sim_groups" not in json.loads(client.calls[0][2]["data"]["config"])


class TestPlotEverything:
    """plots says it all: there is no second way to ask for every figure."""

    def test_true_is_forwarded(self):
        client, _ = _run([{"job_id": "v1"}], plots=True)
        assert client.calls[0][2]["json"]["config"]["plots"] is True

    def test_nothing_is_sent_when_not_asked_for(self):
        client, _ = _run([{"job_id": "v1"}])
        assert "plots" not in client.calls[0][2]["json"]["config"]

    def test_plot_all_is_gone(self):
        with pytest.raises(TypeError):
            _run([{"job_id": "v1"}], plot_all=True)


class TestGroupShape:
    """A group's value is a list of runs. A bare string is not one.

    ``{"fm": "one.parquet"}`` is the natural thing to write for a group of
    one, and it used to count the path's characters as runs and fail with
    "Maximum 25 simulations per validation job" — a number the caller never
    wrote anywhere.
    """

    @staticmethod
    def _submit(**kwargs):
        return ValidationResource(FakeClient([{"job_id": "v1"}])).run(
            **{**IDENTITY, **kwargs}
        )

    def test_a_string_names_itself_not_the_file_count(self):
        with pytest.raises(ValueError, match=r"sim_files\['fm'\] must be a list"):
            self._submit(sim_files={"fm": "one.parquet"})

    def test_the_message_shows_the_fix(self):
        with pytest.raises(ValueError, match=r"write \['one.parquet'\]"):
            self._submit(sim_files={"fm": "one.parquet"})

    def test_sim_ids_groups_are_checked_the_same_way(self):
        with pytest.raises(ValueError, match=r"sim_ids\['abm'\] must be a list"):
            self._submit(sim_ids={"abm": "sim_abc"})

    def test_a_non_iterable_group_is_named_plainly(self):
        with pytest.raises(ValueError, match=r"not NoneType"):
            self._submit(sim_ids={"abm": None})

    def test_a_real_list_still_passes(self):
        client = FakeClient([{"job_id": "v1"}])
        ValidationResource(client).run(sim_ids={"abm": ["a", "b"]}, **IDENTITY)
        assert client.calls[0][2]["json"]["sim_ids"] == {"abm": ["a", "b"]}

    def test_the_count_still_catches_too_many(self):
        with pytest.raises(ValueError, match="Maximum 25"):
            self._submit(sim_ids={"a": ["x"] * 13, "b": ["y"] * 13})


class TestTickSizeIsNotAsked:
    """It is read off the historical day, so passing one is a mistake.

    The value a caller passed never reached a computation — the impact
    response has always used the one pulse-check looks up — so accepting it
    only let a result disagree with itself.
    """

    def test_run_does_not_take_it(self):
        with pytest.raises(TypeError, match="ticksize"):
            ValidationResource(FakeClient([{"job_id": "v1"}])).run(
                sim_ids=SIM_IDS, ticksize=0.1, **IDENTITY
            )

    def test_it_is_not_sent(self):
        client, _ = _run([{"job_id": "v1"}])
        assert "ticksize" not in client.calls[0][2]["json"]

    def test_an_upload_does_not_send_it_either(self):
        client = FakeClient([{"job_id": "v1"}])
        ValidationResource(client).run(sim_files=[("a.parquet", b"x")], **IDENTITY)
        assert "ticksize" not in client.calls[0][2]["data"]


class TestBothSourcesAtOnce:
    """Your own parquet and platform runs in one job.

    Anything with files goes multipart, because bytes cannot travel in a JSON
    body — so a mixed job is an upload that also names sim_ids. Only the
    uploads' own grouping is sent: the server offsets the platform runs past
    the files, so the offset has one implementation rather than two.
    """

    @staticmethod
    def _submit(**kwargs):
        client = FakeClient([{"job_id": "v1"}])
        ValidationResource(client).run(**{**IDENTITY, **kwargs})
        call = client.calls[0][2]
        return call, json.loads(call["data"]["config"])

    def test_a_mixed_job_goes_to_the_upload_endpoint(self):
        call, _ = self._submit(
            sim_files=[("a.parquet", b"x")], sim_ids=["sim_a"]
        )
        assert "files" in call and call["data"]["sim_ids"] == json.dumps(["sim_a"])

    def test_only_the_uploads_grouping_is_sent(self):
        """The server owns the offset; sending both would double-count it."""
        _, config = self._submit(
            sim_files={"fm": [("a.parquet", b"x")]}, sim_ids={"abm": ["s"]}
        )
        assert config["sim_groups"] == {"fm": [0]}

    def test_a_mapping_of_ids_travels_as_json(self):
        call, _ = self._submit(
            sim_files=[("a.parquet", b"x")], sim_ids={"abm": ["s1", "s2"]}
        )
        assert json.loads(call["data"]["sim_ids"]) == {"abm": ["s1", "s2"]}

    def test_ids_alone_still_go_as_json(self):
        client = FakeClient([{"job_id": "v1"}])
        ValidationResource(client).run(sim_ids=SIM_IDS, **IDENTITY)
        assert "json" in client.calls[0][2]
        assert "sim_ids" not in client.calls[0][2].get("data", {})

    def test_neither_is_refused(self):
        with pytest.raises(ValueError, match="Pass sim_ids, sim_files, or both"):
            ValidationResource(FakeClient([])).run(**IDENTITY)

    def test_the_cap_counts_both_sources(self):
        with pytest.raises(ValueError, match="together"):
            ValidationResource(FakeClient([])).run(
                sim_files=[("a.parquet", b"x")] * 13,
                sim_ids=["s"] * 13,
                **IDENTITY,
            )


class TestReference:
    """Two datasets compared directly: the reference stands where the
    historical day would, and is never one of the runs."""

    def test_no_reference_sends_none(self):
        client, _ = _run([{"job_id": "v1"}])
        assert "reference_sim_id" not in client.calls[0][2]["json"]

    def test_a_reference_run_goes_beside_the_sim_ids(self):
        client, _ = _run([{"job_id": "v1"}], reference_sim_id="sim_ref")
        method, path, kwargs = client.calls[0]
        assert (method, path) == ("POST", "/validation/run")
        assert kwargs["json"]["reference_sim_id"] == "sim_ref"

    def test_a_reference_file_goes_multipart_as_its_own_part(self):
        client = FakeClient([{"job_id": "v1"}])
        ValidationResource(client).run(
            sim_files=[("b.parquet", b"y")],
            reference_file=("a.parquet", b"x"),
            **IDENTITY,
        )
        method, path, kwargs = client.calls[0]
        assert (method, path) == ("POST", "/validation/run/upload")
        parts = [(field, part[0]) for field, part in kwargs["files"]]
        assert parts == [("sim_files", "b.parquet"), ("reference_file", "a.parquet")]

    def test_a_reference_file_against_platform_runs_alone(self):
        client = FakeClient([{"job_id": "v1"}])
        ValidationResource(client).run(
            sim_ids=["sim_a"], reference_file=("a.parquet", b"x"), **IDENTITY
        )
        _, path, kwargs = client.calls[0]
        assert path == "/validation/run/upload"
        assert [field for field, _ in kwargs["files"]] == ["reference_file"]
        assert kwargs["data"]["sim_ids"] == json.dumps(["sim_a"])

    def test_a_reference_does_not_count_toward_the_cap(self):
        client = FakeClient([{"job_id": "v1"}])
        ValidationResource(client).run(
            sim_files=[("a.parquet", b"x")] * MAX_SIM_FILES,
            reference_file=("r.parquet", b"r"),
            **IDENTITY,
        )
        assert len(client.calls) == 1

    def test_both_references_are_refused(self):
        client = FakeClient()
        with pytest.raises(ValueError, match="not both"):
            ValidationResource(client).run(
                sim_ids=SIM_IDS,
                reference_sim_id="sim_ref",
                reference_file=("a.parquet", b"x"),
                **IDENTITY,
            )
        assert client.calls == []


class TestPagingAndStatus:
    """Matching pulse-api-pod 1.69.0: a paged list and a lightweight poll."""

    def test_list_jobs_pages(self):
        client = FakeClient([{"total": 60, "limit": 10, "offset": 10, "jobs": []}])
        ValidationResource(client).list_jobs(limit=10, offset=10)
        assert client.calls[0][2]["params"] == {"limit": 10, "offset": 10}

    def test_list_jobs_starts_at_the_beginning(self):
        client = FakeClient([{"total": 0, "limit": 50, "offset": 0, "jobs": []}])
        ValidationResource(client).list_jobs()
        assert client.calls[0][2]["params"] == {"limit": 50, "offset": 0}

    def test_status_asks_the_cheap_endpoint(self):
        """Not get_job: the full result is large and tier-filtered."""
        client = FakeClient([{"job_id": "v1", "status": "running", "is_complete": False}])
        out = ValidationResource(client).get_job_status("v1")
        assert client.calls[0][1] == "/validation/jobs/v1/status"
        assert out["is_complete"] is False
