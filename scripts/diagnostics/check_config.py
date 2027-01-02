"""Report the active model configuration without printing credentials."""
import config


def main():
    print(f"對話後端：{config.DEFAULT_LLM_TYPE}")
    print(f"LM Studio 模型識別名稱：{config.LMSTUDIO_MODEL}")
    print(f"Discord Token 已設定：{bool(config.TOKEN)}")


if __name__ == "__main__":
    main()
