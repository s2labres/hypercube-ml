import io
import os
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import Mock, patch

from experiments import run_all_experiments as runner
from experiments.tests.helpers import TemporaryDirectoryTest


def run(arguments: list[str]) -> tuple[int, str]:
    output = io.StringIO()
    with redirect_stdout(output):
        code = runner.main(arguments)
    return code, output.getvalue()


class SelectionTests(unittest.TestCase):
    def test_every_experiment_runs_by_default(self) -> None:
        arguments = []

        args = runner.parse_arguments(arguments)

        self.assertEqual(args.experiments, list(runner.EXPERIMENTS))

    def test_unknown_experiment(self) -> None:
        arguments = ["vtt", "other"]

        with redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):
                runner.parse_arguments(arguments)

    def test_dry_run_prints_the_commands_only(self) -> None:
        arguments = ["--dry-run", "--published", "--classifiers", "DrebinSVM"]

        with patch.object(runner.subprocess, "run") as run_mock:
            code, output = run(arguments)

        self.assertEqual(code, 0)
        run_mock.assert_not_called()
        self.assertIn("experiments.vtt.evaluate data/vtt/manifest.json "
                      "--classifiers DrebinSVM --published", output)
        self.assertIn("motivational_plots DrebinSVM APIGraph", output)

    def test_every_step_is_an_existing_module(self) -> None:
        args = runner.parse_arguments([])

        modules = [step.module for name in args.experiments
                   for step in runner.EXPERIMENTS[name](args)]

        for module in modules:
            with self.subTest(module=module):
                path = runner.ROOT / "experiments" / module.replace(".", "/")
                self.assertTrue(path.with_suffix(".py").exists())


class ExecutionTests(TemporaryDirectoryTest):
    def setUp(self) -> None:
        super().setUp()
        patcher = patch.object(runner, "ROOT", Path(self.root))
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_missing_inputs_are_reported(self) -> None:
        with patch.object(runner.subprocess, "run") as run_mock:
            code, output = run(["vtt"])

        self.assertEqual(code, 1)
        self.assertIn("missing data/vtt/manifest.json", output)
        run_mock.assert_not_called()

    def test_a_failure_does_not_stop_the_next_steps(self) -> None:
        for name in ("data/unified_gp_metadata.json",
                     "data/apk_vt_timestamps_db.json"):
            path = Path(self.root, name)
            path.parent.mkdir(exist_ok=True)
            path.touch()

        with patch.object(runner.subprocess, "run") as run_mock:
            run_mock.side_effect = [Mock(returncode=2),
                                    Mock(returncode=0)]
            code, output = run(["timestamp_tables"])

        self.assertEqual((code, run_mock.call_count), (1, 2))
        self.assertIn("failed with code 2", output)
        self.assertTrue(os.path.exists(os.path.join(
            self.root, "experiment_outputs/logs/table_3_generator.log")))

    def test_each_plot_has_its_own_log(self) -> None:
        step = runner.Step("a.motivational_plots", ["HCC", "APIGraph"], [])

        with patch.object(runner.subprocess, "run") as run_mock:
            run_mock.return_value.returncode = 0
            with redirect_stdout(io.StringIO()):
                status = runner.run_step(step, Path(self.root), False)

        self.assertEqual(status, "ok")
        self.assertIn("motivational_plots_HCC_APIGraph.log",
                      os.listdir(self.root))


if __name__ == '__main__':
    unittest.main()
