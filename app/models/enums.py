"""Enums shared by more than one model. This module imports no models."""
import enum


class RuleMetric(str, enum.Enum):
    DCP = "dcp"            # delivery completion %, threshold in percent
    CCP = "ccp"            # collection completion %, threshold in percent
    INACTIVE = "inactive"  # time without activity, threshold in minutes


class RuleBasedOn(str, enum.Enum):
    TODAY = "today"  # add the other values once confirmed


class RunStatus(str, enum.Enum):
    SUCCESS = "success"
    FAILED = "failed"