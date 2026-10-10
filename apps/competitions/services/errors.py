class ServiceError(Exception):
    """Foydalanuvchiga ko'rsatiladigan biznes-qoida xatosi (xabar o'zbek tilida)."""

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message
