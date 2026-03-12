TASKS = [
    {
        "id": "T1",
        "name": "Architectural overview",
        "complexity": 2,
        "prompt": (
            "I'm a new developer joining the project at d:/Teocci/Devs/go/go-sigil. "
            "Give me a thorough architectural overview: what language(s) are used, "
            "how many files and symbols exist, what are the main packages, "
            "and how do the top-level components interact with each other?"
        ),
    },
    {
        "id": "T2",
        "name": "Map the savings system",
        "complexity": 3,
        "prompt": (
            "In the codebase at d:/Teocci/Devs/go/go-sigil, investigate the token "
            "savings tracking system. Find all functions that record, store, and retrieve "
            "savings data. Trace the data flow from recording to persistence, and identify "
            "which components call the savings recording function."
        ),
    },
    {
        "id": "T3",
        "name": "Release diff summary",
        "complexity": 2,
        "prompt": (
            "The repository at d:/Teocci/Devs/go/go-sigil has a git tag v0.1.1. "
            "Summarize what changed between v0.1.1 and the current state: "
            "which Go functions and types were added, which were modified, "
            "and which were removed? Group changes by package."
        ),
    },
    {
        "id": "T4",
        "name": "Who calls Index()?",
        "complexity": 4,
        "prompt": (
            "In d:/Teocci/Devs/go/go-sigil, find the Index method on the Indexer type. "
            "Trace the complete call chain: who calls it directly, and who calls those "
            "callers? List each caller by name, type, and file."
        ),
    },
    {
        "id": "T5",
        "name": "Code review and next steps",
        "complexity": 4,
        "prompt": (
            "Review the codebase at d:/Teocci/Devs/go/go-sigil. "
            "Identify the 3 most impactful code quality issues or missing features. "
            "For each, explain the problem and suggest a concrete fix or implementation. "
            "Base your suggestions on what you can read in the code."
        ),
    },
]
