# Study coach agent (future)

- A LangChain deep agent that reviews a signed-in user's attempt history and finds their weak topics. It then suggests what to study next and exercises to try.
- It is built as a managed deep agent and deployed to LangSmith, which also practices the skills the certification covers.
- It reads data only through tools that call this project's API, and only for the user who asked.
- It is traced like the rest of the system.
- It is not part of the first release. Attempt history is stored in a structured format now so the agent can use it later.
