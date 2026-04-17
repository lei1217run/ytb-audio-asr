from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class ErrorPayload:
    error_code: int
    error_type: str
    stage: str
    message: str
    retryable: bool
    suggestion: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "error_code": self.error_code,
            "error_type": self.error_type,
            "stage": self.stage,
            "message": self.message,
            "retryable": self.retryable,
            "suggestion": self.suggestion,
        }


class YtbAudioAsrError(RuntimeError):
    def __init__(
        self,
        *,
        error_code: int,
        stage: str,
        message: str,
        retryable: bool,
        suggestion: str | None = None,
    ) -> None:
        super().__init__(message)
        self.payload = ErrorPayload(
            error_code=error_code,
            error_type=self.__class__.__name__,
            stage=stage,
            message=message,
            retryable=retryable,
            suggestion=suggestion,
        )


class ValidationError(YtbAudioAsrError):
    def __init__(self, message: str, *, suggestion: str | None = None) -> None:
        super().__init__(
            error_code=2,
            stage="startup_validation",
            message=message,
            retryable=False,
            suggestion=suggestion,
        )


class ProviderConfigMissing(YtbAudioAsrError):
    def __init__(self, message: str, *, suggestion: str | None = None) -> None:
        super().__init__(
            error_code=8,
            stage="startup_validation",
            message=message,
            retryable=False,
            suggestion=suggestion,
        )


class DependencyMissing(YtbAudioAsrError):
    def __init__(self, message: str, *, suggestion: str | None = None) -> None:
        super().__init__(
            error_code=7,
            stage="doctor",
            message=message,
            retryable=False,
            suggestion=suggestion,
        )


class DownloadFailed(YtbAudioAsrError):
    def __init__(self, message: str, *, suggestion: str | None = None) -> None:
        super().__init__(
            error_code=3,
            stage="downloading",
            message=message,
            retryable=True,
            suggestion=suggestion,
        )


class AudioProcessingFailed(YtbAudioAsrError):
    def __init__(self, message: str, *, suggestion: str | None = None) -> None:
        super().__init__(
            error_code=4,
            stage="processing_audio",
            message=message,
            retryable=True,
            suggestion=suggestion,
        )


class ModelCallFailed(YtbAudioAsrError):
    def __init__(self, message: str, *, suggestion: str | None = None) -> None:
        super().__init__(
            error_code=5,
            stage="transcribing",
            message=message,
            retryable=True,
            suggestion=suggestion,
        )


class RecoveryFailed(YtbAudioAsrError):
    def __init__(self, message: str, *, suggestion: str | None = None) -> None:
        super().__init__(
            error_code=6,
            stage="recovery",
            message=message,
            retryable=False,
            suggestion=suggestion,
        )

