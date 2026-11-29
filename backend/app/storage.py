from pathlib import Path

from .config import get_settings


class Storage:
    def __init__(self):
        self.settings = get_settings()
        self.root = self.settings.data_dir / "objects"
        self.root.mkdir(parents=True, exist_ok=True)
        self.client = None
        if self.settings.storage_backend == "s3":
            import boto3
            from botocore.config import Config
            self.client = boto3.client(
                "s3", endpoint_url=self.settings.s3_endpoint,
                aws_access_key_id=self.settings.s3_access_key,
                aws_secret_access_key=self.settings.s3_secret_key,
                region_name=self.settings.s3_region,
                config=Config(connect_timeout=5, read_timeout=20, retries={"max_attempts": 2}, s3={"addressing_style": "path"}),
            )

    def path(self, key: str) -> Path:
        target = (self.root / key).resolve()
        if not target.is_relative_to(self.root.resolve()):
            raise ValueError("Chave de armazenamento inválida")
        return target

    def put(self, key: str, data: bytes) -> None:
        if self.client:
            self.client.put_object(Bucket=self.settings.s3_bucket, Key=key, Body=data)
        else:
            path = self.path(key)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)

    def get(self, key: str) -> bytes:
        if self.client:
            return self.client.get_object(Bucket=self.settings.s3_bucket, Key=key)["Body"].read()
        return self.path(key).read_bytes()

    def delete(self, key: str) -> None:
        if self.client:
            self.client.delete_object(Bucket=self.settings.s3_bucket, Key=key)
        else:
            self.path(key).unlink(missing_ok=True)
