"""Detach a manager-approved CA-21 phase using the same process boundary."""

from evaluation.ca21.launcher import binding
from evaluation.unseen.mac_supervisor import detach

if __name__ == "__main__":
    detach("evaluation.ca21.launcher", binding)
