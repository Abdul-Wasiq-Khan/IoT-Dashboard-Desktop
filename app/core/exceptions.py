"""Application exception types."""


class IoTDashboardError(Exception):
    """Base exception for expected operational failures."""


class ValidationError(IoTDashboardError):
    """Raised when external input cannot be validated."""


class StorageError(IoTDashboardError):
    """Raised when local persistence fails."""