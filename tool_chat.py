from datetime import datetime
from ollama import chat

def get_current_time(format: str="%Y-%m-%d %H:%M:%S") -> str:
    """Get current local date and time.

    Args:
        format:format date in string e.g. '%Y-%m-%d %H:%M:%S'.
    """
    return datetime.now().strftime(format)

def calculate_rect_area(width: float, height: float) -> float:
    """Calculate rectangle area
     
    Args:
        width: width of rectangle
        height: height of rectangle

       """
    return width * height

tools={"get_current_time":get_current_time,
       "calculate_rect_area":calculate_rect_area
       }

messages=[
    {
        "role":"system",
        "content":"you are useful assistant. Use provided tools when needed."
    }
]
print("Tool Chat started! Type 'exit' to quit.\n")

while True:
    u_Input=input("You: ").strip()
    if u_Input.lower() in {"exit","quit"}:
        break
    messages.append({"role":"user",
                     "content":u_Input})
    response=chat(
        model="qwen3:4b",
        messages=messages,
        tools=list(tools.values())
    )
    messages.append(response.message)

    if response.message.tool_calls:
        for tool_call in response.message.tool_calls:
            f_name=tool_call.function.name
            f_args=tool_call.function.arguments
            print(f" Tool Called: {f_name}{f_args}")

            fn=tools.get(f_name)
            if fn:
                result=fn(**f_args)
                messages.append({
                    "role":"tool",
                    "name":f_name,
                    "content":str(result),
                })

        final_response=chat(model="qwen3:4b",messages=messages)
        reply=final_response.message.content
        messages.append({"role":"assistant","content":reply})
        print(f"AI: {reply}\n")
    else:
        print(f"AI: {response.message.content}\n")
