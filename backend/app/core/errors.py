from fastapi import HTTPException, status


class AppError(HTTPException):
    def __init__(self, status_code: int, detail: str, code: str = "ERROR"):
        super().__init__(status_code=status_code, detail={"message": detail, "code": code})


class InvalidCredentialsError(AppError):
    def __init__(self):
        super().__init__(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials.",
            code="INVALID_CREDENTIALS",
        )


class AccountLockedError(AppError):
    def __init__(self, minutes_remaining: int = 15):
        super().__init__(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Account locked due to consecutive failed attempts. Try again in {minutes_remaining} minutes.",
            code="ACCOUNT_LOCKED",
        )


class AccountInactiveError(AppError):
    def __init__(self, status_name: str = "inactive"):
        super().__init__(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Account is {status_name}. Please contact your administrator.",
            code="ACCOUNT_INACTIVE",
        )


class ForbiddenRoleError(AppError):
    def __init__(self):
        super().__init__(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access forbidden: insufficient role permissions.",
            code="FORBIDDEN_ROLE",
        )


class CSRFError(AppError):
    def __init__(self):
        super().__init__(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid or missing CSRF token.",
            code="CSRF_FAILED",
        )
