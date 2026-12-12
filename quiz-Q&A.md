# Building and Deploying Managed Agents

## Module 1

### Managed Agents Overview

Q: What file does every "managed deep agent" need?
A: agent.py

Q: You give a plain LLM, with no harness, the job of researching a topic across dozens of sources. Why does it struggle?
A: It cannot take actions, has no plan, and has no where to track its work

Q: You switch your agent's model from anthropic:claude-sonnet-4-6 to openai:gpt-5.5. What else do you need to do?
A: Add your OpenAI API key to .env

Q: `mda init` command does what?
A: Creates a starter project for you

Q: `mda dev` command does what?
A: Runs your agent on your own machine and opens it in LangSmith Studio

Q: `mda deploy` command does what?
A: Packages your project and hosts it on LangSmith

Q: An "agent" is what?
A: "an LLM plus a harness"

Q: What comes with a "managed deepagent"?
A: A harness and a runtime.

Q: The `define_deep_agent` function requires which argument?
A: The "name" of the agent

Q: Your deep agent's model provider's API key goes in what file?
A: .env

Q: What are the three parts to an agent?
A: The business logic, the harness, and the runtime

Q: What is the "business logic" of your agent?
A: The model it runs on; its instructions; the tools it can call; the skills it can use

Q: What does a "harness" do?
A: Runs the agent; gives the agent the right context at the right time; lets the agent plan its work, read and write files, load a skill, and more; ultimately allows the agent to complete long, complex jobs

Q: What does an agent's "runtime" include?
A: A server and an API; durable runs; ability to keep users' identities separate; Sandboxes which let your agent write code; a Channel which puts your agent in other services

Q: What does a valid `define_deep_agent` function call look like?
A:
```
agent = define_deep_agent(
    name="research-assistant",
    model="ollama:LiquidAI/lfm2.5-2.6b",
)
```

### 
