"""BitWeave DRM – Test Runner Script.

Runs all unit tests in tests/ directory and executes demo smoke test.
Works out-of-the-box on standard Python standard library without external dependencies.

Usage:
    python run_all_tests.py
"""

import importlib.util
import inspect
import os
import sys

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)


def discover_and_run_test_files():
    tests_dir = os.path.join(PROJECT_ROOT, "tests")
    test_files = [
        f for f in sorted(os.listdir(tests_dir))
        if f.startswith("test_") and f.endswith(".py")
    ]

    total_tests = 0
    passed_tests = 0
    failed_tests = 0

    print("=" * 70)
    print("🧪 Running BitWeave DRM Unit Tests")
    print("=" * 70)

    for file_name in test_files:
        module_name = file_name[:-3]
        file_path = os.path.join(tests_dir, file_name)

        spec = importlib.util.spec_from_file_location(module_name, file_path)
        if spec is None or spec.loader is None:
            continue
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        # Find all test_ functions in module
        test_funcs = [
            (name, func) for name, func in inspect.getmembers(module, inspect.isfunction)
            if name.startswith("test_")
        ]

        print(f"\n📂 {file_name} ({len(test_funcs)} tests):")

        for test_name, test_func in test_funcs:
            total_tests += 1
            try:
                test_func()
                passed_tests += 1
                print(f"  ✓ {test_name} ... PASSED")
            except Exception as e:
                failed_tests += 1
                print(f"  ✗ {test_name} ... FAILED: {e}")

    print("\n" + "=" * 70)
    print(f"📊 Test Results: {passed_tests}/{total_tests} Passed | {failed_tests} Failed")
    print("=" * 70)

    # 2. Run Smoke Integration Test
    print("\n🚀 Running Integration Smoke Test (demo_cli.py --demo)")
    print("-" * 70)
    try:
        from demo_cli import run_demo
        demo_schema = os.path.join(PROJECT_ROOT, "schemas", "system_state_v1.json")
        run_demo(cycles=50, schema_path=demo_schema, seed=42, verbose=False, save_path="")
        print("\n✅ Integration Smoke Test Passed!")
    except Exception as e:
        print(f"\n❌ Integration Smoke Test Failed: {e}")
        failed_tests += 1

    return failed_tests == 0


if __name__ == "__main__":
    success = discover_and_run_test_files()
    sys.exit(0 if success else 1)
