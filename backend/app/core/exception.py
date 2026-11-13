class GearShareException(Exception):
    """Exception de base pour l'application."""
    def __init__(self, message: str):
        self.message = message

class NotFoundException(GearShareException):
    pass

class ConflictException(GearShareException):
    pass

class ForbiddenException(GearShareException):
    pass