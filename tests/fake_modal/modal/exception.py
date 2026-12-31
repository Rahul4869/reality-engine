"""The errors of the stand-in of Modal's client (tests/test_freemotion.py), named as the real client names them."""


class Error(Exception): pass
class AuthError(Error): pass
class PermissionDeniedError(Error): pass
class InvalidError(Error): pass
class ResourceExhaustedError(Error): pass
class RemoteError(Error): pass
class ConnectionError(Error): pass
class FunctionTimeoutError(Error): pass
class NotFoundError(Error): pass
