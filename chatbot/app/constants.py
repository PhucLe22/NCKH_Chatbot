from enum import IntEnum, StrEnum


class StatusCode(IntEnum):
    OK = 200
    BAD_REQUEST = 400
    UNAUTHORIZED = 401
    NOT_FOUND = 404
    INTERNAL_ERROR = 500


class Message(StrEnum):
    SUCCESS = "Success"
    SERVER_ALIVE = "Server is alive"
    DB_CONNECTED = "Database connection successful"
    ENV_FETCHED = "Environment variables fetched"
    QUERY_PROCESSED = "Query processed successfully"
    ERROR_DB = "Database error"
    ERROR_PROCESSING = "AI processing failed"
