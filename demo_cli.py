"""BitWeave DRM – Interactive CLI & Demo Execution Script."""

import argparse
import os
import sys
from bitweave_drm import (
    BitWord,
    BitMemory,
    BitRule,
    BitSatisfactionTracker,
    BitGovernor,
    EntropyMonitor,
    DeterministicLCG,
    StateManager
)


DEFAULT_SCHEMA_PATH = os.path.join(os.path.dirname(__file__), "schemas", "system_state_v1.json")


def run_demo(cycles: int, schema_path: str, seed: int, verbose: bool, save_path: str):
    print("=" * 65)
    print("🧵 BitWeave DRM – Self-Describing Bitwise Rule Matrix Demo")
    print("=" * 65)

    if not os.path.exists(schema_path):
        print(f"Error: Schema file not found at {schema_path}")
        sys.exit(1)

    # 1. Initialize Memory and Load Schema
    memory = BitMemory()
    with open(schema_path, "r", encoding="utf-8") as f:
        schema_content = f.read()
    schema_id = memory.register_schema(schema_content)
    schema = memory.get_schema(schema_id)
    print(f"[Init] Schema '{schema_id}' registered successfully (Width: {schema.width}-bit).")
    print(f"[Init] Fields: {list(schema.fields.keys())}")

    # 2. Auto-generate Rules from bindings + add extra expand rules for Φ dynamics
    rules = memory.create_rules_from_bindings(schema_id)

    # Add extra expand-polarity rules to create imbalance and show governor perturbation
    rules.extend([
        BitRule(rid="exp_flags_active", fields=[(0x3F << 12, 0x01 << 12)], polarity=1),
        BitRule(rid="exp_priority_high", fields=[(0x0F << 8, 0x0A << 8)], polarity=1),
    ])

    print(f"[Init] Generated {len(rules)} rules ({sum(1 for r in rules if r.polarity > 0)} expand, "
          f"{sum(1 for r in rules if r.polarity < 0)} protect, "
          f"{sum(1 for r in rules if r.polarity == 0)} neutral).")

    # 3. Initialize Adaptive components
    tracker = BitSatisfactionTracker()
    for r in rules:
        tracker.register_rule(r)

    governor = BitGovernor(phi_threshold=0.6, lcg_seed=seed)
    # BUG-1 FIX: stagnation_cycles=15 per spec; dedicated revival_lcg separates
    # the context generation stream from the revival perturbation stream
    entropy_mon = EntropyMonitor(stagnation_threshold=0.35, stagnation_cycles=15)

    ctx_lcg = DeterministicLCG(seed)           # Context generation stream
    revival_lcg = DeterministicLCG(seed + 1)   # Dedicated revival stream (isolated)

    print(f"[Init] Running simulation for {cycles} cycles (Seed: {seed})...\n")

    # 4. Simulation Loop
    for cycle in range(1, cycles + 1):
        # Generate pseudo-random context bitword matching schema width
        raw_val = ctx_lcg.next_int()
        if schema.width == 64:
            raw_val = (raw_val << 32) | ctx_lcg.next_int()
        ctx = BitWord(raw_val, width_bits=schema.width)

        # Evaluate rules and record in satisfaction tracker
        for r in rules:
            satisfied = memory.evaluate_bound(ctx, r)
            for f_idx in range(len(r.fields)):
                tracker.observe(r.rid, f_idx, satisfied)

        # Balance Φ harmony
        perturbed = governor.balance(rules, tracker, cycle=cycle)

        # Check entropy stagnation
        stagnant = entropy_mon.observe_cycle(tracker)
        revived = []
        if stagnant:
            revived = entropy_mon.emergency_revive(rules, revival_lcg)

        if verbose or cycle % 10 == 0 or cycle == cycles or perturbed or revived:
            phi = governor.compute_phi(rules)
            rates = tracker.get_all_rates()
            entropy = entropy_mon.compute_entropy(rates)

            status_flags = []
            if perturbed:
                status_flags.append(f"XOR-Perturbed: {perturbed}")
            if revived:
                status_flags.append(f"EMERGENCY-REVIVED: {revived}")

            flag_str = f" | {' '.join(status_flags)}" if status_flags else ""
            print(f"Cycle {cycle:03d} | Context: {ctx} | Φ: {phi:+.2f} | H: {entropy:.3f}{flag_str}")

    print("\n" + "=" * 65)
    print("📊 Simulation Summary")
    print("=" * 65)
    print(f"Total Cycles Completed: {cycles}")
    final_phi = governor.compute_phi(rules)
    final_rates = tracker.get_all_rates()
    final_entropy = entropy_mon.compute_entropy(final_rates)
    print(f"Final Φ Balance      : {final_phi:+.3f}")
    print(f"Final Entropy H      : {final_entropy:.3f}")
    print(f"Total Perturbations  : {len(governor.get_perturbation_log())}")
    print(f"Entropy Streak       : {entropy_mon.get_streak()}")
    print("Rule Confidence Rates:")
    for rid, rate in final_rates.items():
        rule_obj = next(r for r in rules if r.rid == rid)
        print(f"  - [{rule_obj.polarity:+d}] {rid:22s}: {rate*100:5.1f}%")

    if save_path:
        StateManager.save(
            save_path,
            memory=memory,
            rules=rules,
            tracker=tracker,
            governor=governor,
            entropy_monitor=entropy_mon,
            cycle=cycles
        )
        print(f"\n[Persistence] Full state saved to {save_path}")


def main():
    parser = argparse.ArgumentParser(description="BitWeave DRM Module Demo & CLI")
    parser.add_argument("--demo", action="store_true", help="Run 100-cycle demo simulation")
    parser.add_argument("--cycles", type=int, default=100, help="Number of cycles to run (default: 100)")
    parser.add_argument("--schema", type=str, default=DEFAULT_SCHEMA_PATH, help="Path to JSON schema file")
    parser.add_argument("--seed", type=int, default=42, help="Seed for PRNG determinism (default: 42)")
    parser.add_argument("--verbose", action="store_true", help="Print status for every cycle")
    parser.add_argument("--save", type=str, default="", help="Optional output JSON snapshot path")

    args = parser.parse_args()

    if args.demo or len(sys.argv) > 1:
        run_demo(args.cycles, args.schema, args.seed, args.verbose, args.save)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
