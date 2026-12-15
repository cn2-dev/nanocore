"""Offline integration tests for Python FFI, Supervisor, Backends, and Router."""

import unittest

from cn2_nanocore.backends import build_backend_command, list_backends
from cn2_nanocore.ffi import Config, NanocoreError, NanocoreFFI
from cn2_nanocore.router import TieredRouter
from cn2_nanocore.supervisor import ScaleToZeroSupervisor


class TestNanocoreSDK(unittest.TestCase):
    def setUp(self) -> None:
        self.ffi = NanocoreFFI()

    def test_governor_budget_hard_stop(self) -> None:
        gov = self.ffi.create_governor(Config(64 * 1024 * 1024, 128 * 1024 * 1024, 1000, 5000))
        try:
            self.ffi.record_usage(gov, 500, 2048, 32, 16, 400)
            self.assertEqual(self.ffi.remaining_budget(gov), 600)
            with self.assertRaises(NanocoreError) as ctx:
                self.ffi.record_usage(gov, 100, 2048, 10, 10, 700)
            self.assertEqual(ctx.exception.code, -3)
        finally:
            self.ffi.destroy_governor(gov)

    def test_scale_to_zero_wake_and_hibernate(self) -> None:
        sup = ScaleToZeroSupervisor(self.ffi, idle_timeout_ms=1000)
        try:
            self.assertEqual(sup.state, ScaleToZeroSupervisor.STATE_HIBERNATING)
            sup.wake(1000)
            self.assertEqual(sup.state, ScaleToZeroSupervisor.STATE_ACTIVE)
            self.assertFalse(sup.reap_idle(1500))
            self.assertTrue(sup.reap_idle(2000))
            self.assertEqual(sup.state, ScaleToZeroSupervisor.STATE_HIBERNATING)
        finally:
            sup.close()

    def test_backends_and_router_dispatch(self) -> None:
        names = {b.name for b in list_backends()}
        self.assertEqual(names, {"llama.cpp", "bitnet.cpp", "airllm", "daemon"})

        cmd = build_backend_command("llama.cpp", "q4.gguf", port=9000)
        self.assertEqual(cmd[0], "llama-server")
        self.assertIn("--mmap", cmd)
        self.assertIn("q4.gguf", cmd)

        router = TieredRouter()
        self.assertEqual(router.route(128, 5000).backend, "bitnet.cpp")
        self.assertEqual(router.route(1024, 5000).backend, "llama.cpp")
        self.assertEqual(router.route(4096, 5000).backend, "airllm")
        # Budget-constrained downgrade
        self.assertEqual(router.route(4096, 200).backend, "bitnet.cpp")
        with self.assertRaises(NanocoreError):
            router.route(128, 50)


if __name__ == "__main__":
    unittest.main()
