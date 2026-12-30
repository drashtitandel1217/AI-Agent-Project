import asyncio
import json
from mcp import Client,StdioServerParameters

async def main()->None:
    server_params=StdioServerParameters(command="python",
                                         args=["demo_server.py"])

    async with Client(server_params) as client:
        print(f"Connected! Protocol version: {client.protocol_version}\n")
        response=await client.list_tools()
        print(f"Discovered{len(response.tools)} tool(s):\n")

        for tool in response.tools:
            print(f"Tool: {tool.name}")
            print(f"Description: {tool.description}")
            print("Input Schema (Parameters):")
            print(json.dumps(tool.input_schema,indent=4))

            props=tool.input_schema.get("properties",{})
            required=set(tool.input_schema.get("required",[]))
            for param_name, param_info in props.items():
                req_label="required" if param_name in required else "optional"
                print(f"{param_name}:{param_info.get('type')} ({req_label})")
            print()

        result=await client.call_tool("add",{"a":2,"b":3})
        print(f"Sample call_tool('add',{{'a':2,'b':3}})->{result.structured_content}")

if __name__=="__main__":
    asyncio.run(main())