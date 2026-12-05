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

class ValidationException(GearShareException):
    pass

class EmailAlreadyUsedError(GearShareException):
    """Levée lors d'une inscription avec un email déjà présent en base."""
    pass