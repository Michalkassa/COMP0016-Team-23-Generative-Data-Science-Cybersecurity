# Running Ollama on cream / vanilla (VS Code)

## One-time setup

### 1. SSH config (on your laptop)

1. In VS Code, install the **Remote - SSH** extension (by Microsoft).
2. Press `Ctrl+Shift+P`, run **Remote-SSH: Open SSH Configuration File**, and pick the first file (e.g. `C:\Users\<you>\.ssh\config`).
3. Paste this, replacing `yourcsname` with your **CS username** (no angle brackets), and save:

```
Host knuckles
  HostName knuckles.cs.ucl.ac.uk
  User yourcsname

Host cream vanilla
  HostName %h.cs.ucl.ac.uk
  User yourcsname
  ProxyJump knuckles
```

`ProxyJump knuckles` means "go through the knuckles gateway first", because cream and vanilla can't be reached directly from outside CS.

### 2. First connection

Click the `><` button (bottom left) → **Connect to Host** → `vanilla` / `cream`.
- Platform: choose **Linux**.
- "has fingerprint ..." prompt: choose **Continue** (don't type anything there).
- Enter your CS password twice (knuckles, then vanilla / cream).

### 3. Install Ollama in your home folder

Open a terminal (`` Ctrl+` ``) and run:

```
mkdir -p ~/ollama
```
```
curl -fsSL https://ollama.com/download/ollama-linux-amd64.tar.zst | tar x --zstd -C ~/ollama
```
```
~/ollama/bin/ollama -v
```

This downloads the latest Linux version of Ollama (about 3.3 GB) into `~/ollama`. The last line shows the version (tested with 0.40.22). A warning "could not connect to a running Ollama instance" is normal here.

### 4. Clone the repo

```
git clone https://github.com/Michalkassa/COMP0016-Team-23-Generative-Data-Science-Cybersecurity.git
```

### 5. Download a model

Start Ollama first (steps 3–4 in "Every time" below), then in another terminal:

```
env OLLAMA_HOST=127.0.0.1:11500 ~/ollama/bin/ollama pull qwen3.5:4b
```

`qwen3.5:4b` (about 3.7 GB) is just a small model for testing. You can pull a different one if you want, but keep it small: the home quota is 10 GB and Ollama already uses about 3.3 GB. Our final model is not decided yet; bigger models will go in the shared project store once TSG has set it up (issue #33).

Your home folder is the same on every CS machine, so you only do the one-time setup once.

## Every time

### 1. Connect

`><` → **Connect to Host** → `vanilla` / `cream`. Open a terminal with `` Ctrl+` ``.

### 2. Stop any old Ollama

```
tmux kill-session -t ollama
```

Stops Ollama if it is still running from last time. If it says "can't find session" or "no server running", that's fine.

### 3. Get a GPU

```
source /opt/cuda/scripts/CUDA_VISIBILITY.csh
```

Picks a free GPU and limits you to that one (the rule is one GPU per user). If it says "All GPUs are in use", connect to the other machine instead.

### 4. Start Ollama

```
tmux new -s ollama
```

Opens a background window called `ollama`. Programs in it keep running after you disconnect.

```
source /opt/cuda/scripts/CUDA_VISIBILITY.csh
```

The new window doesn't remember your GPU, so get it again here.

```
env OLLAMA_HOST=127.0.0.1:11500 ~/ollama/bin/ollama serve
```

Starts Ollama on port 11500 (not the default 11434, to avoid clashing with other users). Wait for `Listening on 127.0.0.1:11500`, then leave this window open.

### 5. Open the project

**File → Open Folder** → `COMP0016-Team-23-Generative-Data-Science-Cybersecurity` → **OK**. After the window reloads, open a new terminal with `` Ctrl+` ``.

### 6. Set up the terminal (every new terminal)

```
source /opt/Python/Python-3.11.5_Setup.csh
```

Switches to Python 3.11. Our project needs Python 3.11 or newer, and the default on these machines is 3.6.

```
setenv OLLAMA_URL http://127.0.0.1:11500
```

Tells the runner where Ollama is.

```
setenv OLLAMA_MODEL qwen3.5:4b
```

Tells the runner which model to use.

```
setenv OLLAMA_THINK 0
```

Optional. Turns off the model's thinking, which makes replies much faster. Leave it out if you want the model to reason more (slower, often better on hard tasks).

### 7. Run

```
python D2-Meta-Statistician/runner.py coordinator "Hello, who are you?"
```

Change `coordinator` to talk to another agent, and the text in quotes to change the message.
