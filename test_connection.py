import ollama

MODEL = "qwen3:4b"


def main() -> None:
    try:
        response = ollama.chat(
            model=MODEL,
            messages=[{"role": "user", "content": "Say hello in one sentence."}],
            think=False,
        )
    except ollama.ResponseError as error:
        print(f"Ollama error: {error.error}")
    except ConnectionError:
        print("Cannot reach Ollama. Open the Ollama app and try again.")
    else:
        print(response.message.content.strip())


if __name__ == "__main__":
    main()