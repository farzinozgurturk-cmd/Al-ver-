import pytest

from hypercore.remote_gpu import RemoteGPUClient, RemoteGPUError


def test_remote_gpu_requires_endpoint_and_token(monkeypatch):
    monkeypatch.delenv("ALVER_REMOTE_GPU_URL", raising=False)
    monkeypatch.delenv("ALVER_REMOTE_GPU_TOKEN", raising=False)
    with pytest.raises(RemoteGPUError, match="URL"):
        RemoteGPUClient()


def test_remote_gpu_requires_https():
    with pytest.raises(RemoteGPUError, match="HTTPS"):
        RemoteGPUClient("http://worker.example", "token")


def test_remote_gpu_requires_token():
    with pytest.raises(RemoteGPUError, match="TOKEN"):
        RemoteGPUClient("https://worker.example", "")
