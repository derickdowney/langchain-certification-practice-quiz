# NOTES
- Revise all of these questions so that it consistently uses the term "Deep Agents harness" with that specific capitalization and such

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
from managed_deepagents import define_deep_agent

agent = define_deep_agent(
    name="research-assistant",
    model="anthropic:claude-sonnet-4-6",
)
```

Q: How do managed agents pass your .env values to deployment?
A: As secrets

Q: What's another term for "adding an argument into the `define_deep_agent` function"?
A: "Wiring in" or "wired in" (e.g., "wiring in middleware")

### Context

Q: Beyond the managed deep agent's "agent.py" file, what does every other file do?
A: They either give the agent context, hold application code, or turns on managed infrastructure.

Q: Context is what?
A: Everything a model can see when it makes a decision, including the system prompt, the conversation so far, and the results of any tools it has called.

Q: The quality of an agent's work depends upon what?
A: The quality of its context.

Q: What happens when an agent has too little context?
A: The agent has to guess, leading to inaccurate responses.

Q: What happens when an agent has too much context?
A: The important details get buried, leading to inaccurate agent responses.

Q: In a managed deepagent, what files configure an agent's context?
A: Its `instructions.md` file and its `skills/` folder

Q: What is a "context window"?
A: The limit on how much an LLM can read at once.

Q: How does the deep agent harness prevent the context window from filling up?
A: When the conversation fills about 85% of the model's context window (by default), it makes a separate model call to summarize older messages; When a single tool call returns a huge result, the harness writes the full result to a file, and the agent only sees a short preview of the file's contents and its path, so it will only open the file if it needs more information.

Q: When a deep agent harness summarizes the existing conversation in order to reduce how much is loaded into an LLM's current context window, its summary keeps what information?
A: What the user is trying to do, the key facts and decisions so far, the files the agent created, what's left to do, and full versions of the most recent messages, with older messages saved to a file that the agent can read back if needed.

Q: What is a managed deepagent's `instructions.md` file?
A: The files whose contents is always loaded into an agent's context and defines the agent's identity, rules, and style.

Q: What does a valid `instructions.md` file contents look like?
A:
```
# Research Assistant

You are a research assistant for a product team. You find reliable
sources, compare what they say, and give clear, concise answers.

## Rules

- Always cite your sources with links.
- If sources disagree, say so instead of picking one.
- If you can't find a reliable source, say you don't know.

## Style

- Lead with the answer, then give the supporting detail.
- Keep answers under 300 words unless asked for more.
```

Q: What does it mean to "define the hard cases" when it comes to the `instructions.md` rules section?
A: It is guidance to the LLM for what to do when it can't reliably complete the user's request, such as when it can't find a reliable source.

Q: Is "Be careful with sources" an example of a good rule? Why or why not?
A: No, it is too vague.

Q: What should the `instructions.md` "style" section define?
A: How it should stylize its answers to a user, such as "Keep answers under 200 words."
Q: What's the relationship between an agent's "system prompt" and the `instructions.md` file?
A: An agent's system prompt always includes instructions from the deep agent harness telling the agent about its built-in abilities, and then adds the contents of the `instructions.md` file alongside those built-in prompts

Q: What's the risk of the `instructions.md` file?
A: It is always loaded into context, so making this file too large will unnecessarily fill up an agent's context window.

Q: Will models always obey an `instructions.md` rules 100% of the time? Why or why not?
A: Not necessarily. This files contents are more "suggestions" to the model, rather than "unbreakable laws."

Q: What's a skill?
A: A playbook for one repeatable task.

Q: What files and/or folders are required to make a skill?
A: A folder named after the skill using kabob case, containing a `SKILL.md` file

Q: What part of a skill is loaded into an agent's window at startup?
A: It's name and description.

Q: What is a skill's "frontmatter"?
A: The name for the short header containing the skill's name and description.

Q: What is the major benefit of a `SKILL.md` compared to the `instruction.md` file?
A: A `SKILL.md` only loads the full contents of the file into the LLM's current context when it decides it needs the contents to complete a specific procedure or task

Q: A `SKILL.md` can include the name of a specific function to call when executing the skill.
A: True

Q: You can include URL links in a `SKILL.md` for the agent to open when executing the skill.
A: True

Q: What's an example of a valid `SKILL.md` file?
A:
```
---
name: brand-guidelines
description: Use when creating anything customer-facing, like emails, posts, or reports.
---

# Brand Guidelines

## Typography
- Use Inter for headings and body text.

## Colors
- Primary: #0066CC
- Accent: #F5C26B

## Tone of voice
- Friendly and direct. Short sentences, no jargon.
- Speak to the customer as "you", never "the user".
```

Q: When is a skill fully loaded into an agent's context?
A: When the current task matches a skill's description.

Q: Why is the description of a skill critical?
A: It's the only thing the agent can reference when deciding whether a skill applies.

Q: What should always be included in a skill's description?
A: Clear instructions about "when" to use the skill.

Q: What is "progressive disclosure"?
A: Showing a short summary first and revealing the details only when they're needed.

Q: What is a skill's "metadata"?
A: It's `name` and `description`

Q: When is a skill's "metadata" loaded into a model's context?
A: Always, on every model call

Q: What is a skill's "instructions"?
A: It's the full body of one `SKILL.md` file

Q: When is a skill's "instructions" loaded into a model's context?
A: When a task matches that skill's description.

Q: What is a skill's "supporting files"?
A: The scripts, templates, or reference docs in the skill's folder.

Q: When are a skill's "supporting files" loaded into a model's context?
A: Only when the `SKILL.md` tells the agent to use them

Q: What's the difference between a "tool" and a "skill"?
A: A tool is a function the agent calls, while a skill is a set of instructions that the agent reads which often include which tools to use and how.

Q: What does a "scripts" folder contain within a skill's folder?
A: Scripts relevant to the skill that the model can call.

Q: What's a good example of a skill that calls a script?
A:
```
---
name: arxiv-search
description: Search the arXiv preprint repository for research papers. Use when the user asks about academic papers, recent research, or scientific literature.
---

# arXiv Search

Search arXiv for papers matching the user's query.

## Instructions

1. Read `/skills/arxiv-search/scripts/search.py`, and write a copy of it into your sandbox workspace as `/workspace/search.py`.
2. Run `python /workspace/search.py "<the user's query>"`.
3. Present each result with its title, authors, a short summary, and the link.
4. If the user asks about a specific paper, open its link for the full abstract.
```

Q: What does an agent need in order to execute a script contained within a skill?
A: A sandbox.

Q: What is the link for the website defining the standards every skill should follow?
A: https://agentskills.io/specification

Q: Whats a good sign that you should create a skill?
A: If you find yourself repeating the same rules and guidelines everytime you prompt an agent.

Q: What do you have to add into the `agent.py` in order for your agent to discover your skills?
A: Nothing. The deepagent harness discovers them automatically, as long as you place them within a `skills/` directory at the root agent level.

Q: Your agent can modify its own `instructions.md` and skills directories.
A: False.


### Context Hub

Q: What is "Context Hub"?
A: A section of the LangSmith portal that allows any person on your team to view and edit context (such as `instructions.md` and skills) directly in LangSmith

Q: After modifying context in LangSmith's "Context Hub", you must redeploy your agent.
A: False

Q: What happens after you save a change to some context file using LangSmith's content hub?
A: The change is committed to your git repository, enabling version-control of the changes.

Q: What is a major benefit of LangSmith's "Context Hub"?
A: You can change an agents context directly through the LangSmith portal instead of needing to clone the git repository, commit changes, push the changes, then redeploy the agent.

Q: If your local context files are different than the Context Hub files (because someone editing the files when you started working), what happens when you run `mda deploy`?
A: It stops and asks whether to overwrite the Context Hub version with your local copy, defauling to "keeping" the Context Hub version and discarding your local version.

Q: When you launch `mda dev`, changes to your local Context Hub do not impact your deployed agent's actual Context Hub.
A: True.


### Tools and Middleware

#### Tools

Q: What is a tool?
A: A function your agent can call to take an action or get information.

Q: Tools turn a model that talks into what?
A: An agent that acts.

Q: Who actually executes tool calls?
A: The harness.
W: The model.

Q: What does a model see after a tool call executes correctly?
A: The result of the tool call, delivered by the harness into model's context.

Q: What are the two actions a model can take after a tool call finishes running?
A: Return its response to the user, or call another tool.

Q: What built-in tools does the deepagent harness come with?
A: Tools for interacting with files and for delegating tasks to subagents.

Q: Tools are application code.
A: True.

Q: What are the two ways to provide tools into your deep agent?
A: You can write them yourself, or connect to a MCP server which provides tools written by a third party.

Q: Where do tools live in a deepagent project?
A: Within Python files in a "tools/" directory in the agent's root

Q: How do you turn a Python function into a tool?
A: Add the `@tool` decorator

Q: What composes a tool's schema?
A: A Python function's name, arguments, and docstring

Q: A model cannot read the application code of the tools it can call.
A: True.

Q: A user should not use type hints when creating a Python function called as a tool.
A: False.

Q: Tools are automatically "wired in" to agents, instead of declared in code by the harness developer.
A: False.

Q: What must a developer do to add tools to a deep agent?
A: Within the `agent.py` file, they must import all tool functions and pass a list of the functions into the `define_deep_agents` `tools` parameter.

Q: A model can ask for several tool calls in a single turn.
A: True.

Q: Tool calls can never run in parallel.
A: False.

Q: Are the results of parallel tool calls running within a single turn streamed back to the model as they're completed?
A: No. The model sees all of the results together after all tools finish running.


#### MCP

Q: What does "MCP" stand for?
A: Model Context Protocol

Q: What is MCP?
A: An open standard for connecting agents to tools from external services, without writing those tools yourself.

Q: When working with MCP, who is the host and who is the client?
A: The MCP server is the host and your agent is the client.

Q: After an agent first connects to an MCP server, what does the server provide to the agent?
A: A list of tool schemas for all of the tools available on that server

Q: What does an MCP server provide to a agent after finishing a tool call?
A: The result of the tool run.

Q: How do you add MCP servers to a managed deep agent?
A: Add `define_mcp` functions to an `mcp.py` file within the `tools/` directory

Q: What built-in MCP server comes with managed agents?
A: Parallel's web search MCP server

Q: What do you have to change in your `agent.py` file to get connect MCP servers to your agent?
A: Nothing.

Q: What is added as a prefix to tools loaded from an MCP server?
A: The server's name, to prevent naming collision with other MCP servers' tool names

Q: How do you restrict the number of tools your agent can use from an MCP server?
A: Add a list of specific tools to the `include_tools` argument in the `define_mcp` function within your `tools/mcp.py` file

Q: What does it mean that "tools/mcp.py" is "managed configuration"?
A: As long as the file exists, the managed agent includes it automatically. The user does not need to modify the `agent.py` file to include it in the configuration.


#### Human in the Loop

Q: The `instructions.md` is the correct place to require human approval before taking action.
A: False

Q: What is "human in the loop"?
A: Having the agent pause before a sensitive action is taken, and getting the person's approval before continuing the tool call loop

Q: How do you configure which tool calls require a "human in the loop"?
A: Add the list of tools to the `interrupt_on` argument in the `define_deep_agent` function within your `agent.py`

Q: What choices are presented to a human in the loop?
A: Approve, Edit, and Reject

Q: What happens after a human in the loop "approves" a tool call?
A: The harness runs the call exactly as the agent wrote it

Q: What happens after a human in the loop "edits" a tool call?
A: The harness runs the call using the arguments defined by the human

Q: What happens after a human in the loop "rejects" a tool call?
A: The harness blocks the call from happening and informs the agent

Q: What happens while awaiting a response from a human in the loop?
A: The deployment saves the run's progress

Q: What happens to an agent while awaiting a response from a human in the loop?
A: The agent stops running completely

Q: When running LangSmith Studio locally via `mda dev`, devs cannot see nor respond to interrupted "human in the loop" calls.
A: False


#### Middleware

Q: What's the difference between "tools" and "middleware"?
A: An agent decides when a "tool" is called, whereas the developer decides when "middleware" is called

Q: What are all of the hook locations for middleware within the Deep Agents harness?
A: @before_agent, @before_model, @wrap_tool_call, @after_model, @after_agent

Q: Does middleware get called conditionally or unconditionally?
A: Unconditionally

Q: What directory does custom middleware live within?
A: middleware/

Q: How do you declare when some middleware's function should fire?
A: With a decorator that describes the hook location

Q: What must a developer do to add middleware to a deep agent?
A: Within the `agent.py` file, they must import all middleware functions and pass a list of the functions into the `define_deep_agents` `middleware` parameter.

Q: What is contained within the `langchain.agents.middleware` module?
A: Pre-built middleware

Q: What does the pre-built `ModelCallLimitMiddleware` do?
A: Stops a model call after a specified `run_limit` is reached

Q: What's an example of something the pre-built `PIIMiddleware` can do?
A: Redacts email addresses before they reach the model

Q: What are the two type of middleware you can use?
A: Pre-built and custom

Q: Which of the following are middleware that are already included in the Deep Agents harness?
A: SummarizationMiddleware, FilesystemMiddleware

Q: Imagine you want to automatically retry a failed model call or tool call. What Deep Agents feature should you utilize?
A: Middleware

Q: Imagine you want to record every tool call and its result. What Deep Agents feature should you utilize?
A: Middleware

Q: Should middleware functions always be synchronous, asynchronous, both, or neither?
A: Asynchronous

Q: Where can you find all of LangChain's pre-built middleware?
A: https://docs.langchain.com/oss/python/langchain/middleware/built-in


#### Subagents

Q: What is a subagent?
A: A specialized agent that your main agent can hand work off to.

Q: Each subagent has what?
A: Its own prompt, context window, model, and tools

Q: What are benefits of subagents?
A: The main agent gets a subagent's result without every step it took to get there.
A: A subagent can have a focused prompt, and the model and tools that suit its job.
A: Some subagents can run while the main agent keeps talking to the user.

Q: How does a main agent hand off work to a subagent?
A: Using a built-in tool called `task`

Q: How does a main agent decide which subagent to use for a given task?
A: It reads the description of all available subagents

Q: Main agent's see subagents as "just another tool".
A: True

Q: A subagent does not see the main agent's conversation by default.
A: True

Q: A subagent can ask the main agent follow-up questions.
A: False

Q: Subagents get their own filesystem, totally separate from the main agent's filesystem.
A: False

Q: Subagents can only call tools that are also available to the main agent?
A: False

Q: A main agent can run multiple subagents in parallel.
A: True

Q: What must a developer do to declare a subagent within the Deep Agents harness?
A: Within the `agent.py` file, they must pass a list of the dictionaries into the `define_deep_agents` `subagents` parameter.

Q: What dictionary contents are the minimum required to create a subagent?
A: A `name` and a `description`

Q: Which of the following are good practices when declaring subagents?
A: Tell it exactly what to return to the main agent.
A: Use one subagent for many assignments. (e.g., one "researcher" subagent used to research 5 different competitors)
A: Match the model to the job.

Q: Each subagent starts with no memory of earlier calls
A: True

Q: How can agents and subagents communicate?
A: The initial task description written by the agent for the subagent
A: Accessing files within the shared filesystem

Q: What happens if an agent calls `task` multiple times in one turn?
A: Multiple subagents are spawned and run in parallel.

Q: Where do you declare the "expected response format and length" for a subagent?
A: In the subagent's `system_prompt` parameter

Q: What happens if an agent wants to delegate work but no subagent's description is appropriate for the task?
A: It runs the `general-purpose` subagent that is built into the Deep Agents harness.

Q: Is the `general-purpose` agent synchronous or asynchronous?
A: Asynchronous

Q: Which of the following do subagents inherit from the main agent (unless explicitly overridden in subagent's configuration dictionary)?
A: `model`
A: `tools`
A: `interrupt_on`
A: `permissions`
Wrong: `instructions.md`
Wrong: skills
Wrong: middleware
Wrong: memory

Q: How do you give a subagent skills?
A: List them in its `skills` field, or list `"\skills\"` to give it all of them.

Q: When do subagents see your `instructions.md`?
A: Never

Q: What's the difference between a "subagent" and an "async subagent"?
A: After launching an "async subagent", the main agent keeps working. After launching a "subagent", the main agent pauses and waits for the response.

Q: Can a user chat with a main agent while it waits for a subagent's reponse?
A: No. The user can only chat with a main agent while it waits for an async subagent's response.

Q: How do you change a "subagent" into an "async subagent"?
A: Set its `async` parameter to `true`

Q: An async subagent runs on what?
A: It's own thread

Q: Managed Agents builds each async subagent as its own:
A: Graph

Q: Managed Agents determines the async subagents in your application at:
A: Build time
Wrong: Run time

Q: What happens to async subagents created by a function or a loop?
A: They get no graph and fail to start.

Q: Which tools come with every main agent?
A: `start_async_task`
A: `check_async_task`
A: `update_async_task`
A: `cancel_async_task`
A: `list_async_task`

Q: What happens when you run `mda eval` on a main agent that uses async subagents?
A: The evaluation fails because `mda eval` runs without a LangSmith Agent Server

Q: What happens if an async subagent reports back while the main agent is busy?
A: The main agent receives the result before the next model call in the run.

Q: What happens if an async subagent reports back while the main agent is idle?
A: The subagent wakes up the main agent with a new run.

Q: What happens if an async subagent reports back while the main agent is awaiting a response from a human-in-the-loop?
A: The main agent receives the result after the human responds.

Q: A subagent can never pause to ask approval from a human-in-the-loop.
A: False

Q: What happens when an async subagent's `mode` is set to `fork`?
A: The subagent starts with a copy of the main agent's conversation

Q: What happens when an async subagent's `update_strategy` is set to `enqueue`?
A: New instructions are "queued" for the subagent to read after the current run ends instead of interrupting the current run

Q: What happens when an async subagent's `notify_parent` is set to `False`?
A: After a subagent finishes its run, it will not wake an idle main agent

Q: How do you use an async subagent's `webhook` parameter?
A: You pass in a URL that you want the subagent to call when it finishes its run

Q: How do you use an async subagent's `graph_id` parameter?
A: You don't. Managed Agents manages it for you.

Q: How do you use an async subagent's `url` parameter?
A: You don't. Managed Agents manages it for you.

Q: How do you use an async subagent's `headers` parameter?
A: You don't. Managed Agents manages it for you.

Q: How do you use an async subagent's `runnable` parameter?
A: You don't. Managed Agents manages it for you.


