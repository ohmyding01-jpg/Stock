"""Core trading-research workflows."""

from .merger_arb import MergerArbWorkflow
from .options_flow import OptionsFlowWorkflow
from .acquisition_bait import AcquisitionBaitWorkflow
from .activist_tracker import ActivistTrackerWorkflow
from .portfolio import PortfolioWorkflow

__all__ = [
    "MergerArbWorkflow",
    "OptionsFlowWorkflow",
    "AcquisitionBaitWorkflow",
    "ActivistTrackerWorkflow",
    "PortfolioWorkflow",
]
