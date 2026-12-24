from abc import ABC, abstractmethod
from typing import Dict, Any

class BaseFactor(ABC):
    """Abstract Base Class for all individual quantitative factors."""
    @property
    @abstractmethod
    def name(self) -> str:
        """Name of the factor (e.g., 'factor_politician')."""
        pass

    @abstractmethod
    def calculate(self, ticker: str, **kwargs) -> float:
        """
        Calculates raw factor score for the ticker.
        Returns a float that will be cross-sectionally ranked / normalized.
        """
        pass
