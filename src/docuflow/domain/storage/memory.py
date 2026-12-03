class InMemoryStorage:
    def __init__(self)-> None:
        self.files : dict[str, bytes] = {}

    async def put(self, key: str, data: bytes, content_type: str) -> None:
            self.files[key] = data

    async def get(self, key: str) -> bytes:
        return self.files[key]

    async def delete(self, key: str) -> None:
        self.files.pop(key, None)

