import subprocess
import unittest
from unittest.mock import patch

from launch import prepare_config, query_available_gpus


class GPUQueryTest(unittest.TestCase):
    @patch("launch.subprocess.run")
    def test_reads_gpu_rows_from_stdout(self, run):
        run.return_value = subprocess.CompletedProcess(
            "nvidia-smi", 0, stdout="0, 24512\n2, 19996\n", stderr="Warning\n"
        )
        self.assertEqual(query_available_gpus(), [(0, 24512), (2, 19996)])

    @patch("launch.subprocess.run")
    def test_reports_driver_mismatch_instead_of_parsing_failed_output(self, run):
        run.return_value = subprocess.CompletedProcess(
            "nvidia-smi",
            18,
            stdout="Failed to initialize NVML: Driver/library version mismatch\n",
            stderr="NVML library version: 580.196\n",
        )
        with self.assertRaises(SystemExit) as failure:
            query_available_gpus()
        self.assertEqual(
            str(failure.exception),
            "Strata could not query NVIDIA GPUs (nvidia-smi exit 18).\n"
            "Failed to initialize NVML: Driver/library version mismatch\n"
            "NVML library version: 580.196",
        )


class LaunchTest(unittest.TestCase):
    def test_occupied_gpu_and_context(self):
        state, config = prepare_config({"gpus":3,"ctx":65536}, {"args":["--max-context","131072"]}, [(0,2000),(1,24000),(2,24000),(3,24000)], "private-key")
        self.assertEqual(state["gpu_ids"], [1,2,3])
        self.assertEqual(config["gpu"], [1,2,3])
        self.assertEqual(config["args"][config["args"].index("--max-context")+1], "65536")
    def test_long_context(self):
        for context in (196608, 262144):
            state, cfg = prepare_config({"gpus":4,"ctx":context}, {"args":["--max-context","131072"]}, [(i,24000) for i in range(4)], "key")
            self.assertEqual(state["ctx"], context)
            self.assertEqual(cfg["args"][cfg["args"].index("--max-context")+1], str(context))
    def test_insufficient_gpus(self):
        with self.assertRaises(ValueError):
            prepare_config({"gpus":4}, {"args":[]}, [(0,1000),(1,24000),(2,24000),(3,24000)], "key")
    def test_single_gpu_removes_split(self):
        _, config = prepare_config({"gpus":1}, {"args":["--max-context","131072"],"layer_split":"auto"}, [(0,1000),(2,24000)], "key")
        self.assertEqual(config["gpu"], 2)
        self.assertNotIn("layer_split", config)

if __name__ == "__main__":
    unittest.main()
