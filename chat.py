from ollama import chat
messages=[
    {
        "role": "system",
        "content":"You are local AI Assistant"
    }
]
print("Chat Started! Type 'exit' to quit\n")

while True:
    u_Input=input("You:").strip()
    if u_Input.lower() in {"exit","quit"}:
        break

    messages.append({"role":"user",
                     "content":u_Input})

    response=chat(model="qwen3:4b",messages=messages)
    reply=response.message.content
    messages.append({"role":"assistant","content":reply})

    print(f"AI: {reply}\n")