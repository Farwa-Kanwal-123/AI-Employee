---
skill_name: process_dropped_file
description: Reads a .md file from Needs_Action, creates a simple plan, moves the file to Done, and logs the action.
version: bronze-1.0
parameters:
  - file_path: string (path to the file in Needs_Action)
---

## How to use this skill
When a new .md file appears in /Needs_Action:
1. Read the file content
2. Create a file in /Plans called PLAN_{original_filename}.md with simple markdown steps
3. Move the original file from Needs_Action to Done
4. Append one line to Dashboard.md under Recent Activity: "- Processed {filename} at {time}"
