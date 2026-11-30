"""Payload tests for the 0.8.0 surface: validation.run, the fm and fix
resources, and simulation.get_job_logs / run_lrm.

No network — same recorder pattern as test_validation.py. These pin the wire
contract the docs describe: field names, which flags are omitted when unset,
and the client-side sim_files limit that must fail before any bytes move.
"""

import json

import pytest

from simudyne.resources.data import DataResource
from simudyne.resources.fix import FixResource
from simudyne.resources.fm import FmResource
from simudyne.resources.simulation import SimulationResource
from simudyne.resources.validation import ValidationResource


class FakeClient:
    def __init__(self, responses=None):
        self.calls = []
        self._responses = list(responses or [])

    def _request(self, method, path, **kwargs):
        self.calls.append((method, path, kwargs))
        return self._responses.pop(0) if self._responses else {}


class TestRunUpload:
    def test_rejects_empty_before_any_request(self):
        client = FakeClient()
        with pytest.raises(ValueError, match="empty"):
            ValidationResource(client).run(
                "700.HK", "2025-09-01", "omd", "hkex_securities", sim_files=[]
            )
        assert client.calls == []

    def test_rejects_more_than_25_before_any_request(self):
        client = FakeClient()
        files = [(f"sim_{i}.parquet", b"x") for i in range(26)]
        with pytest.raises(ValueError, match="25"):
            ValidationResource(client).run(
                "700.HK", "2025-09-01", "omd", "hkex_securities", sim_files=files
            )
        assert client.calls == []

    def test_multipart_payload_shape(self):
        client = FakeClient([{"job_id": "v1", "status": "pending"}])
        ValidationResource(client).run(
            "700.HK", "2025-09-01", "omd", "hkex_securities",
            sim_files=[("sim_0000.parquet", b"PARQ")],
            statistical=False,
        )
        method, path, kwargs = client.calls[0]
        assert (method, path) == ("POST", "/validation/run/upload")
        data = kwargs["data"]
        assert data["provider"] == "omd" and data["exchange"] == "hkex_securities"
        config = json.loads(data["config"])
        # explicit False sent; unset area flags omitted (tier default)
        assert config["statistical"] is False
        for flag in ("impact", "stylised_facts", "fid", "mind",
                     "run_metrics", "plot_data"):
            assert flag not in config
        [(field, (filename, content, mime))] = kwargs["files"]
        assert field == "sim_files" and filename == "sim_0000.parquet"
        assert content == b"PARQ" and mime == "application/octet-stream"

    def test_reads_paths_from_disk(self, tmp_path):
        p = tmp_path / "sim_0001.parquet"
        p.write_bytes(b"BYTES")
        client = FakeClient([{"job_id": "v1"}])
        ValidationResource(client).run(
            "700.HK", "2025-09-01", "omd", "hkex_securities", sim_files=[p]
        )
        [(_, (filename, content, _))] = client.calls[0][2]["files"]
        assert filename == "sim_0001.parquet" and content == b"BYTES"


class TestFmResource:
    """Only the registry and the live session live on this resource now —
    running an FM is client.simulation.run(engine="fm")."""

    def test_models_path(self):
        client = FakeClient([{}])
        FmResource(client).models()
        assert client.calls[0][:2] == ("GET", "/fm/models")

    def test_live_path_and_omitted_knobs(self):
        client = FakeClient([{}])
        FmResource(client).live("tradefm-hkex", horizon=5000)
        method, path, kwargs = client.calls[0]
        assert (method, path) == ("POST", "/fm/live")
        body = kwargs["json"]
        assert body["model_id"] == "tradefm-hkex" and body["horizon"] == 5000
        # `prompt` is gone from the whole surface: the orchestrator builds
        # every prompt itself and always discarded a caller-supplied one.
        assert "prompt" not in body
        assert "model_args" not in body

    def test_register_sends_testdata_only_when_given(self):
        day = {"provider": "bmll", "exchange": "hkex_securities",
               "symbol": "700", "date": "2026-01-20"}
        client = FakeClient([{}, {}])
        FmResource(client).register("m", "1.0", "img", testdata=day)
        FmResource(client).register("m", "1.0", "img")
        assert client.calls[0][2]["json"]["testdata"] == day
        assert "testdata" not in client.calls[1][2]["json"]

    def test_running_is_not_on_this_resource(self):
        # The merge is the point: a caller who reaches for client.fm.run gets
        # an AttributeError pointing them at client.simulation.run, rather than
        # a second way to submit a job.
        for gone in ("run", "job_status", "job_logs", "available_data"):
            assert not hasattr(FmResource(FakeClient([])), gone)


class TestDataResource:
    def test_available_data_omits_unset_filters(self):
        client = FakeClient([{}])
        DataResource(client).available_data(model_id="tradefm-hkex", limit=5)
        _, path, kwargs = client.calls[0]
        assert path == "/data/available-data"
        assert kwargs["params"] == {"model_id": "tradefm-hkex", "limit": 5}

    def test_shared_filters_are_sent(self):
        client = FakeClient([{}, {}])
        DataResource(client).available_data(
            symbol="700", date_from="2025-07-01", date_to="2025-07-31",
            calibration_status="failed",
        )
        DataResource(client).calibrated_data(q="tencent", calibration_status="calibrated")
        assert client.calls[0][2]["params"] == {
            "symbol": "700", "date_from": "2025-07-01", "date_to": "2025-07-31",
            "calibration_status": "failed",
        }
        assert client.calls[1][2]["params"] == {"q": "tencent", "calibration_status": "calibrated"}

    def test_calibration_state_flag_is_gone(self):
        # Calibration state is always on each date now, so the opt-in is gone.
        with pytest.raises(TypeError):
            DataResource(FakeClient([{}])).available_data(include_calibration_state=True)

    def test_false_flags_are_omitted_true_ones_sent(self):
        client = FakeClient([{}, {}])
        DataResource(client).available_data(symbol="700")
        DataResource(client).available_data(symbol="700", include_stats=True, scanned_only=True)
        assert client.calls[0][2]["params"] == {"symbol": "700"}
        assert client.calls[1][2]["params"] == {"symbol": "700", "include_stats": True, "scanned_only": True}

    def test_calibratable_false_is_sent(self):
        # calibratable is tri-state: False asks for the days that CANNOT be
        # calibrated, so it must reach the server rather than read as unset.
        client = FakeClient([{}])
        DataResource(client).available_data(calibratable=False)
        assert client.calls[0][2]["params"] == {"calibratable": False}

    def test_both_calls_take_the_same_filters(self):
        import inspect
        available = set(inspect.signature(DataResource.available_data).parameters)
        calibrated = set(inspect.signature(DataResource.calibrated_data).parameters)
        # model_id is the only difference: it narrows the raw registry to what
        # one foundation model accepts.
        assert available - calibrated == {"model_id"}
        assert calibrated - available == set()

    def test_shared_docs_are_filled_in(self):
        for method in (DataResource.available_data, DataResource.calibrated_data):
            assert "{filters}" not in method.__doc__ and "{rows}" not in method.__doc__
            assert "calibration_status : " in method.__doc__
            assert "calibration_error" in method.__doc__
            assert "calibratable : bool" in method.__doc__

    def test_calibrated_data_path(self):
        client = FakeClient([{}])
        DataResource(client).calibrated_data(date="2025-09-01")
        _, path, kwargs = client.calls[0]
        assert path == "/data/calibrated-data"
        assert kwargs["params"] == {"date": "2025-09-01"}

    def test_calibrate_moved_under_data(self):
        client = FakeClient([{}])
        DataResource(client).calibrate("700.HK", "2025-09-01", "omd", "hkex_securities")
        method, path, kwargs = client.calls[0]
        assert (method, path) == ("POST", "/data/calibrate")
        assert kwargs["json"]["optimize_adj_params"] is True


class TestRunEngines:
    """One endpoint, two engines. The SDK sends only the fields belonging to
    the engine asked for, because the API rejects the other engine's fields
    rather than ignoring them."""

    MARKET = dict(symbol="700", cal_date="2025-09-02",
                  provider="bmll", exchange="hkex_securities")

    def _body(self, **kwargs):
        client = FakeClient([{}])
        SimulationResource(client).run(**kwargs)
        method, path, call_kwargs = client.calls[0]
        assert (method, path) == ("POST", "/simulation/run")
        return call_kwargs["json"]

    def test_abm_is_the_default_engine(self):
        assert self._body(**self.MARKET)["engine"] == "abm"

    def test_abm_sends_no_model_fields(self):
        body = self._body(scenario="flash_crash", **self.MARKET)
        assert body["scenario"] == "flash_crash"
        for absent in ("model_id", "duration_minutes", "horizon", "device", "model_args", "start_time"):
            assert absent not in body

    def test_fm_sends_no_scenario(self):
        body = self._body(engine="fm", model_id="m", duration_minutes=30, **self.MARKET)
        assert body["model_id"] == "m" and body["duration_minutes"] == 30
        assert "scenario" not in body and "scenario_params" not in body

    def test_fm_sends_start_time_only_when_set(self):
        body = self._body(engine="fm", model_id="m", duration_minutes=30, start_time="10:23:07", **self.MARKET)
        assert body["start_time"] == "10:23:07"
        assert "start_time" not in self._body(engine="fm", model_id="m", **self.MARKET)

    def test_unset_n_runs_is_left_to_the_api(self):
        # The default differs per engine (5 and 1), so the SDK sends nothing
        # rather than keeping a second copy of that rule.
        assert "n_runs" not in self._body(**self.MARKET)

    def test_testdata_run_sends_no_market_fields(self):
        body = self._body(engine="fm", model_id="m")
        for absent in ("symbol", "cal_date", "provider", "exchange"):
            assert absent not in body


class TestFixResource:
    def test_usage_path(self):
        client = FakeClient([{}])
        FixResource(client).usage()
        assert client.calls[0][:2] == ("GET", "/fix/usage")

    MARKET = dict(symbol="700.HK", cal_date="2025-09-02",
                  provider="omd", exchange="hkex_securities")

    def test_run_body_is_the_simulation_body_plus_live_fields(self):
        sim, fix = FakeClient([{}]), FakeClient([{}])
        SimulationResource(sim).run(**self.MARKET, scenario="flash_crash",
                                    exec_algos=[{"type": "order_schedule", "rows_csv": "a,b\n1,2\n"}])
        FixResource(fix).run(**self.MARKET, scenario="flash_crash",
                             exec_algos=[{"type": "order_schedule", "rows_csv": "a,b\n1,2\n"}],
                             speed=4, latency_us=250, start="on_logon", horizon_s=120)
        method, path, kwargs = fix.calls[0]
        assert (method, path) == ("POST", "/fix/run")
        body = kwargs["json"]
        live = {k: body.pop(k) for k in ("speed", "latency_us", "start", "horizon_s")}
        assert live == {"speed": 4, "latency_us": 250, "start": "on_logon", "horizon_s": 120}
        assert body == sim.calls[0][2]["json"]

    def test_run_defaults_and_start_at(self):
        from datetime import datetime, timezone
        client = FakeClient([{}, {}])
        FixResource(client).run(**self.MARKET)
        body = client.calls[0][2]["json"]
        assert (body["speed"], body["latency_us"], body["start"], body["horizon_s"]) \
            == (1, 0, "manual", 600)
        assert "start_at" not in body and "n_runs" not in body
        FixResource(client).run(**self.MARKET,
                                start_at=datetime(2026, 12, 1, 9, tzinfo=timezone.utc))
        assert client.calls[1][2]["json"]["start_at"] == "2026-12-01T09:00:00+00:00"

    def test_unknown_run_argument_fails_before_any_request(self):
        client = FakeClient()
        with pytest.raises(TypeError):
            FixResource(client).run(**self.MARKET, n_run=1)
        assert client.calls == []

    def test_session_controls(self):
        client = FakeClient([{}, {}, {}, {}])
        fix = FixResource(client)
        fix.start("j1")
        fix.set_speed("j1", 2.5)
        fix.stop("j1")
        fix.get_status("j1")
        assert [c[:2] for c in client.calls] == [
            ("POST", "/fix/j1/start"), ("POST", "/fix/j1/speed"),
            ("POST", "/fix/j1/stop"), ("GET", "/fix/j1"),
        ]
        assert client.calls[1][2]["json"] == {"speed": 2.5}


class TestSimulationAdditions:
    def test_run_lrm_payload(self):
        client = FakeClient([{}])
        SimulationResource(client).run_lrm(
            "700", "2025-09-02", "omd", "hkex_securities",
            order_sizes=[10, 50, 100], side="buy",
        )
        method, path, kwargs = client.calls[0]
        assert (method, path) == ("POST", "/simulation/lrm/run")
        body = kwargs["json"]
        assert body["order_sizes"] == [10, 50, 100]
        assert body["strategy"] == "vwap" and body["side"] == "buy"

    def test_get_job_logs_returns_plain_text(self):
        class TextClient(FakeClient):
            base_url = "https://api.test"

            def _request_with_retries(self, method, url, **kwargs):
                self.calls.append((method, url, kwargs))

                class R:
                    text = "engine log line"

                return R()

        client = TextClient()
        out = SimulationResource(client).get_job_logs("job-1")
        assert out == "engine log line"
        assert client.calls[0][1].endswith("/simulation/jobs/job-1/logs")


class TestSimEvents:
    def test_events_path(self):
        client = FakeClient([{"events": []}])
        SimulationResource(client).get_sim_events("a:b:c")
        assert client.calls[0][:2] == ("GET", "/simulation/results/a:b:c/events")

    def test_event_path(self):
        client = FakeClient([{}])
        SimulationResource(client).get_sim_event("a:b:c", "ev1")
        assert client.calls[0][:2] == ("GET", "/simulation/results/a:b:c/events/ev1")

    def test_schedule_orders_path(self):
        client = FakeClient([{"thresholds": {}, "orders": []}])
        out = SimulationResource(client).get_sim_schedule_orders("a:b:c")
        assert client.calls[0][:2] == ("GET", "/simulation/results/a:b:c/schedule-orders")
        assert out == {"thresholds": {}, "orders": []}

    def test_schedule_report_returns_rows(self):
        rows = [{"line": 2, "ref": "genuine-1", "status": "released", "skip_reason": ""},
                {"line": 3, "ref": "spoof-1", "status": "skipped", "skip_reason": "column SIZE: negative"}]
        client = FakeClient([{"sim_id": "a:b:c", "n_rows": 2, "n_skipped": 1, "rows": rows}])
        out = SimulationResource(client).get_sim_schedule_report("a:b:c")
        assert client.calls[0][:2] == ("GET", "/simulation/results/a:b:c/schedule-report")
        assert out == rows

    def test_order_schedule_rows_pass_through_unchanged(self):
        rows = [{"time": "2025-09-02 10:00:00", "ref": "spoof-0", "order_type": "limit",
                 "side": "buy", "size": 500, "price_ref": "near", "offset_ticks": 2, "lifetime_s": 4},
                {"time": "2025-09-02 10:00:01", "ref": "genuine-0", "order_type": "market",
                 "side": "sell", "size": 200}]
        out = SimulationResource._serialize_exec_algos([{"type": "order_schedule", "rows": rows}])
        assert out == [{"type": "order_schedule", "rows": rows}]

    def test_no_orders_conversion(self):
        # The time -> quantity "orders" form is gone; the SDK no longer
        # rewrites it, so the API's 422 reaches the caller unchanged.
        orders = {"2025-09-02 10:00:00": 100}
        out = SimulationResource._serialize_exec_algos([{"type": "order_schedule", "orders": orders}])
        assert out == [{"type": "order_schedule", "orders": orders}]


class TestScheduleCsv:
    CSV = ("time,ref,order_type,side,size,price_ref,offset_ticks,peg\n"
           "2025-09-02 10:00:00,spoof-1,limit,buy,5000,near,2,\n"
           "2025-09-02 10:00:01,genuine-1,limit,sell,200,mid,,true\n")

    def _sent(self, rows_csv):
        client = FakeClient([{"job_id": "j"}])
        SimulationResource(client).run(symbol="700.HK", cal_date="2025-09-02", provider="omd",
                                       exchange="hkex_securities", exec_algos=[{"type": "order_schedule", "rows_csv": rows_csv}])
        algo = client.calls[0][2]["json"]["exec_algos"][0]
        assert set(algo) == {"type", "rows_csv"}
        return algo["rows_csv"]

    def test_text_is_sent_as_is(self):
        assert self._sent(self.CSV) == self.CSV

    def test_path_str_and_path_are_read(self, tmp_path):
        from pathlib import Path
        f = tmp_path / "sched.csv"
        f.write_text(self.CSV)
        assert self._sent(str(f)) == self.CSV
        assert self._sent(Path(f)) == self.CSV

    def test_missing_file_is_refused_before_sending(self, tmp_path):
        with pytest.raises(ValueError, match="no such file"):
            SimulationResource._serialize_exec_algos([{"type": "order_schedule", "rows_csv": str(tmp_path / "nope.csv")}])

    def test_polars_dataframe(self):
        import polars as pl
        df = pl.DataFrame({"time": ["2025-09-02 10:00:00", "2025-09-02 10:00:01"], "ref": ["spoof-1", "genuine-1"],
                           "order_type": ["limit", "limit"], "side": ["buy", "sell"], "size": [5000, 200],
                           "peg": [None, True]})
        assert self._sent(df) == ("time,ref,order_type,side,size,peg\n"
                                  "2025-09-02 10:00:00,spoof-1,limit,buy,5000,\n"
                                  "2025-09-02 10:00:01,genuine-1,limit,sell,200,true\n")

    def test_pandas_dataframe(self):
        pd = pytest.importorskip("pandas")
        df = pd.DataFrame({"time": ["2025-09-02 10:00:00"], "ref": ["spoof-1"], "order_type": ["limit"],
                           "side": ["buy"], "size": [5000], "offset_ticks": [None]})
        assert self._sent(df) == "time,ref,order_type,side,size,offset_ticks\n2025-09-02 10:00:00,spoof-1,limit,buy,5000,\n"

    def test_other_types_are_refused(self):
        with pytest.raises(TypeError, match="rows_csv must be"):
            SimulationResource._serialize_exec_algos([{"type": "order_schedule", "rows_csv": [{"ref": "a"}]}])
