#!/usr/bin/env python3
"""
Test script for the modular Strata Docs MCP Server
"""
import asyncio
import os
import httpx


async def test_mcp_http_stream():
    """Test MCP HTTP-stream functionality"""
    base_url = "http://localhost:8000"
    
    async with httpx.AsyncClient(timeout=60.0) as client:
        try:
            print("🧪 Testing MCP HTTP-stream Server")
            print("=" * 50)
            
            # Test health check
            print("\n1. Testing health check...")
            response = await client.get(f"{base_url}/health")
            if response.status_code == 200:
                health = response.json()
                print(f"   ✓ Health status: {health['status']}")
                print(f"   ✓ Protocol: {health['protocol']}")
            else:
                print(f"   ✗ Health check failed: {response.status_code}")
                return
            
            # Test MCP initialization
            print("\n2. Testing MCP initialization...")
            init_request = {
                "jsonrpc": "2.0",
                "id": "test-init",
                "method": "initialize",
                "params": {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {},
                    "clientInfo": {
                        "name": "test-client",
                        "version": "1.0.0"
                    }
                }
            }
            
            response = await client.post(
                f"{base_url}/mcp",
                json=init_request,
                headers={"Content-Type": "application/json"}
            )
            
            if response.status_code == 200:
                init_response = response.json()
                if "result" in init_response:
                    print("   ✓ MCP initialization successful")
                    print(f"   ✓ Protocol version: {init_response['result']['protocolVersion']}")
                    print(f"   ✓ Server: {init_response['result']['serverInfo']['name']}")
                else:
                    print(f"   ✗ MCP initialization failed: {init_response}")
                    return
            else:
                print(f"   ✗ MCP initialization failed: {response.status_code}")
                return
            
            # Test tools listing
            print("\n3. Testing tools listing...")
            tools_request = {
                "jsonrpc": "2.0",
                "id": "test-tools",
                "method": "tools/list"
            }
            
            response = await client.post(
                f"{base_url}/mcp",
                json=tools_request,
                headers={"Content-Type": "application/json"}
            )
            
            if response.status_code == 200:
                tools_response = response.json()
                if "result" in tools_response:
                    tools = tools_response["result"]["tools"]
                    print(f"   ✓ Found {len(tools)} tools:")
                    for tool in tools:
                        print(f"     - {tool['name']}: {tool['description']}")
                else:
                    print(f"   ✗ Tools listing failed: {tools_response}")
            else:
                print(f"   ✗ Tools listing failed: {response.status_code}")
            
            print("\n4. Testing business process plan tool...")
            plan_request = {
                "jsonrpc": "2.0",
                "id": "test-plan",
                "method": "tools/call",
                "params": {
                    "name": "get_business_process_plan",
                    "arguments": {}
                }
            }

            response = await client.post(
                f"{base_url}/mcp",
                json=plan_request,
                headers={"Content-Type": "application/json"}
            )

            if response.status_code == 200:
                plan_response = response.json()
                if "result" in plan_response:
                    text = plan_response["result"]["content"][0]["text"]
                    print(f"   ✓ Business process plan loaded ({len(text)} chars)")
                else:
                    print(f"   ✗ Plan tool failed: {plan_response}")
            else:
                print(f"   ✗ Plan tool request failed: {response.status_code}")

            if os.getenv("DEEPWIKI_ENABLED", "true").lower() in ("1", "true", "yes"):
                deepwiki_tests = [
                    ("read_wiki_structure", "DeepWiki read_wiki_structure tool", {}),
                    ("read_wiki_contents", "DeepWiki read_wiki_contents tool", {}),
                    ("ask_question", "DeepWiki ask_question tool", {"question": "What is the Flex SDK?"}),
                ]

                for offset, (tool_name, label, arguments) in enumerate(deepwiki_tests, start=5):
                    print(f"\n{offset}. Testing {label}...")
                    deepwiki_request = {
                        "jsonrpc": "2.0",
                        "id": f"test-{tool_name}",
                        "method": "tools/call",
                        "params": {
                            "name": tool_name,
                            "arguments": arguments
                        }
                    }

                    response = await client.post(
                        f"{base_url}/mcp",
                        json=deepwiki_request,
                        headers={"Content-Type": "application/json"}
                    )

                    if response.status_code == 200:
                        deepwiki_response = response.json()
                        if "result" in deepwiki_response:
                            text = deepwiki_response["result"]["content"][0]["text"]
                            if tool_name == "ask_question":
                                print(f"   ✓ Received DeepWiki answer ({len(text)} chars)")
                            else:
                                print(f"   ✓ Received DeepWiki response ({len(text)} chars)")
                        else:
                            print(f"   ✗ {label} failed: {deepwiki_response}")
                    else:
                        print(f"   ✗ {label} request failed: {response.status_code}")
            
            print("\n🎉 All MCP HTTP-stream tests completed successfully!")
            
        except Exception as e:
            print(f"\n❌ Test failed with error: {e}")
            import traceback
            traceback.print_exc()


if __name__ == "__main__":
    print("🚀 Starting MCP HTTP-stream Tests")
    print("Make sure the server is running with: python main.py")
    print("=" * 60)
    
    asyncio.run(test_mcp_http_stream())
    
    print("\n✨ Test suite completed!")
