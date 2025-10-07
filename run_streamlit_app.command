#!/bin/zsh

# Add Python 3.9 user bin directory to PATH (where streamlit is installed)
export PATH="$HOME/Library/Python/3.9/bin:$PATH"

# Navigate to your project directory
cd "$HOME/agentic-workflow-job-applications"

# Run your Streamlit app (this is your correct file name)
streamlit run job_matcher_app.py

# Keep Terminal open after the app exits
echo
read "Press ENTER to close the window..."

