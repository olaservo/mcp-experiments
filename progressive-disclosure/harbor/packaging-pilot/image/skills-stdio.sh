#!/bin/sh
# skilljack-mcp over stdio, serving the pilot's skills through the Skills extension and no tools.
export HOME="${HOME:-/tmp}"
exec skilljack-mcp --static --tools=never "=/opt/pilot/skills"
