"""Plan only. Keep each comparison on one host and retain canonical slot IDs."""

import argparse
import json

from evaluation.unseen import five_model


QUEUES = {
    "ana": (("mistral-local", "glimmer-local"), ("gptoss-local",)),
    "mac": (("gemma-local",), ("nemotron-local",)),
}


def placement(phase):
    if phase == "dev":
        from evaluation.ca22.gate import inventory

        slots = inventory()
    else:
        slots = five_model.inventory(phase)
    hosts = {}
    allocated = []
    for host, groups in QUEUES.items():
        queues = []
        for group in groups:
            indices = [
                i for i, slot in enumerate(slots)
                if slot["model"].split("/", 1)[0] in group
            ]
            if indices:
                queues.append(indices)
                allocated.extend(indices)
        hosts[host] = queues
    if sorted(allocated) != list(range(len(slots))):
        raise ValueError("Expected exactly one assignment per slot")
    return dict(phase=phase, plan_only=True, slots=slots, hosts=hosts)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=["dev", *five_model.PHASES])
    print(json.dumps(placement(parser.parse_args().phase), indent=2))
