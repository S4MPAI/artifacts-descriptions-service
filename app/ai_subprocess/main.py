import os
import platform
import subprocess
import sys

from gpu_detector import detect


def detect_gpu_vendor():
    gpus = detect()
    if not gpus:
        raise RuntimeError("Видеокарты не найдены.")

    return gpus[0].vendor


def install_llama_gpu(vendor: str, os_name: str):
    pip_args = [
        sys.executable,
        "-m",
        "pip",
        "install",
        "llama-cpp-python[server]",
        "--no-cache-dir",
        "--force-reinstall",
    ]
    env_vars = os.environ.copy()

    if vendor == "NVIDIA":
        pip_args.extend(
            [
                "--extra-index-url",
                "https://abetlen.github.io/llama-cpp-python/whl/cu121",
            ]
        )
        env_vars["CMAKE_ARGS"] = "-DGGML_CUDA=on"
    elif vendor == "AMD":
        if os_name == "Windows":
            pip_args.extend(
                [
                    "--extra-index-url",
                    "https://abetlen.github.io/llama-cpp-python/whl/vulkan",
                ]
            )
        else:
            env_vars["CMAKE_ARGS"] = "-DGGML_HIP=on"
            env_vars["FORCE_CMAKE"] = "1"
    else:
        raise RuntimeError(
            "Видеокарта не найдена или неизвестна. Установка CPU-версии."
        )

    try:
        subprocess.check_call(pip_args, env=env_vars)
    except subprocess.CalledProcessError as e:
        raise RuntimeError(f"Ошибка при установке: {e}")


def start_server(model_repo: str, model_file: str, mmproj_file: str, port: int = 8000):
    cmd = [
        sys.executable,
        "-m",
        "llama_cpp.server",
        "--model",
        model_file,  # Имя файла модели
        "--hf_model_repo_id",
        model_repo,  # Репозиторий на Hugging Face
        "--port",
        str(port),
        "--n_gpu_layers",
        "-1",  # -1 означает загрузить все слои на GPU (если поддерживается)
        "--n_ctx",
        "4096",  # Размер контекста
        "--clip_model_path",
        mmproj_file,
        "--chat_template_kwargs",
        '{"enable_thinking": false}',
    ]

    print("Выполняется команда:", " ".join(cmd))
    try:
        subprocess.run(cmd)
    except KeyboardInterrupt:
        print("\nСервер остановлен пользователем.")


if __name__ == "__main__":
    os_name = platform.system()
    vendor = detect_gpu_vendor()
    install_llama_gpu(vendor, os_name)

    MODEL_REPO = "lmstudio-community/Qwen3.5-9B-GGUF"
    MODEL_FILE = "Qwen3.5-9B-Q8_0.gguf"
    MMPROJ_FILE = "mmproj-Qwen3.5-9B-BF16.gguf"

    start_server(MODEL_REPO, MODEL_FILE, MMPROJ_FILE, port=8000)
