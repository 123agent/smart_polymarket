class AppError(Exception):
    pass


class UpstreamTimeoutError(AppError):
    pass


class UpstreamUnavailableError(AppError):
    pass


class UpstreamBadPayloadError(AppError):
    pass
