import traceback
from dataclasses import dataclass
from typing import Optional


@dataclass
class ErrorContext:
    module: str
    function: str
    file_name: str
    line_number: int
    original_error: str
    traceback_text: str


class AppException(Exception):
    def __init__(self, message: str, error_code: str, context: Optional[ErrorContext] = None):
        super().__init__(message)
        self.message = message
        self.error_code = error_code
        self.context = context

    def to_dict(self):
        return {
            "error_code": self.error_code,
            "message": self.message,
            "module": self.context.module if self.context else None,
            "function": self.context.function if self.context else None,
            "file_name": self.context.file_name if self.context else None,
            "line_number": self.context.line_number if self.context else None,
            "original_error": self.context.original_error if self.context else None,
            "traceback": self.context.traceback_text if self.context else None,
        }


def build_exception(exc: Exception, module: str, function: str, message: str, error_code: str) -> AppException:
    tb = traceback.extract_tb(exc.__traceback__)
    last = tb[-1] if tb else None
    context = ErrorContext(
        module=module,
        function=function,
        file_name=last.filename if last else "",
        line_number=last.lineno if last else 0,
        original_error=str(exc),
        traceback_text=traceback.format_exc(),
    )
    return AppException(message=message, error_code=error_code, context=context)
