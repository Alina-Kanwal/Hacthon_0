# Test Task – Filesystem Watcher

This is a test task to verify the filesystem watcher is working correctly.

## Expected Behavior

1. The filesystem watcher detects this new file
2. Reads the content
3. Writes it to `memory/Inbox/` with metadata
4. The original Bronze flow processes it

## Test Checklist

- [ ] Filesystem watcher is running
- [ ] This file appears in `memory/Inbox/`
- [ ] The Inbox file has metadata header (source, type, timestamp)
- [ ] Original Bronze watcher picks it up
- [ ] Action notification created in `memory/Needs_Action/`
- [ ] Original file moved to `memory/Done/`

## Content Summary

**Source:** Filesystem Watcher
**Type:** Test Task
**Priority:** Medium
**Action Required:** Verification

This is a simple test to ensure the modular watchers system integrates properly with the existing Bronze tier infrastructure.
