class AttendanceSynthError(Exception):
    pass


class UnknownReportType(AttendanceSynthError):
    pass


class NoValidVariation(AttendanceSynthError):
    pass


class ParseFailure(AttendanceSynthError):
    pass