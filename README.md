# Hello from the Cloud ☁️

A tiny Flask app that shows your name and a QR code for your LinkedIn profile.
We'll run it on our laptops first, deploy it to AWS EC2, and then set up CI/CD so every
`git push` tests and deploys it automatically.

## Part 1: Run it on your laptop

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
```
Open `app.py` and change `NAME` and `LINKEDIN_URL` to your own name and LinkedIn link. Then run:
```bash
python app.py
```
Open http://localhost:5000. You should see your name and your QR code.

## Part 2: Deploy to AWS EC2

### 1. Launch a server
- In the AWS console, choose your region (top right), then go to **EC2 → Launch instance**.
- Name: `hello-cloud`, OS: **Ubuntu**, instance type: **t3.micro** (free-tier eligible).
- **Key pair:** create a new one and download the `.pem` file. You'll need it for CI/CD.
- Under **Network settings**, allow **SSH** from anywhere and add a rule for **Custom TCP, port 8000** from anywhere.
- Click **Launch instance**.

### 2. Connect to it
Select your instance → **Connect** → **EC2 Instance Connect** → **Connect**.
A terminal opens in your browser. You're now on a computer in an AWS data center.

### 3. Set up the app on the server
```bash
sudo apt update && sudo apt install -y python3-venv git nodejs npm
sudo npm install -g pm2
git clone https://github.com/jai-gok/ashreitech-python-session.git hello-cloud
cd hello-cloud
git checkout main                 # the branch this server deploys
python3 -m venv venv
venv/bin/pip install -r requirements.txt
```

### 4. Start it with PM2
PM2 keeps the app running after you close the terminal and restarts it if it crashes.
```bash
pm2 start "venv/bin/gunicorn --workers 2 --bind 0.0.0.0:8000 app:app" --name hello-cloud
pm2 list
```
Open `http://<your-public-ip>:8000` in your browser. 🎉 Share the link!

Useful PM2 commands:
| Command | What it does |
|---|---|
| `pm2 list` | Show running apps |
| `pm2 logs hello-cloud` | Show the app's logs (Ctrl+C to exit) |
| `pm2 restart hello-cloud` | Restart after a code change |

### 5. Start it again automatically after a reboot
```bash
pm2 startup
```
This prints a `sudo env PATH=...` command. **Copy that command and run it.** Then:
```bash
pm2 save
```

### 6. Use port 80 with Caddy
Caddy is a web server that sits in front of the app as a reverse proxy: visitors use the normal
web port (80) and Caddy passes them to gunicorn on port 8000.

First, in your security group, add rules for **HTTP (port 80)** and **HTTPS (port 443)** from anywhere.

Install Caddy:
```bash
sudo bash -c 'apt update && apt install -y debian-keyring debian-archive-keyring apt-transport-https curl && curl -1sLf "https://dl.cloudsmith.io/public/caddy/stable/gpg.key" | gpg --dearmor -o /usr/share/keyrings/caddy-stable-archive-keyring.gpg && curl -1sLf "https://dl.cloudsmith.io/public/caddy/stable/debian.deb.txt" > /etc/apt/sources.list.d/caddy-stable.list && apt update && apt install -y caddy'
```

Point it at the app and reload it:
```bash
sudo cp deploy/Caddyfile /etc/caddy/Caddyfile
sudo systemctl reload caddy
```
Your site is now at `http://<your-public-ip>`, with no `:8000` needed.

**Have a domain name?** Point it at your server's IP, replace `:80` in `/etc/caddy/Caddyfile`
with the domain (e.g. `hello.example.com`) and reload Caddy again. Caddy gets a free HTTPS
certificate automatically, so your site works at `https://hello.example.com`.

> Prefer Nginx? `deploy/nginx.conf` does the same job; the setup steps are at the top of that file.

## Part 3: CI/CD with GitHub Actions

The pipeline is in `.github/workflows/deploy.yml`. On every push to `main`:
1. **Test (CI):** GitHub installs the app and runs `pytest`.
2. **Deploy (CD):** only if the tests pass, GitHub connects to your EC2 server over SSH,
   pulls the new code, installs packages and runs `pm2 reload hello-cloud`.

To deploy a different branch, change `main` in two places in the file:
under `branches:` and in `git reset --hard origin/main`.

### One-time setup
In your GitHub repo, go to **Settings → Secrets and variables → Actions → New repository secret** and add:

| Name | Value |
|---|---|
| `HOST` | Your server's public IP, e.g. `13.233.10.20` |
| `USERNAME` | `ubuntu` |
| `SSH_KEY` | The full contents of your `.pem` key file, including the `BEGIN` and `END` lines |

### Try it
1. Change something visible, e.g. `<h1>Hi, I am {{ name }}</h1>` → `<h1>Hi, I am {{ name }} 🚀</h1>`
   in `templates/index.html`.
2. Commit and push.
3. Open the **Actions** tab on GitHub and watch it go green.
4. Refresh your site. The change is live!

### See CI protect production
In `app.py`, change `{"status": "ok"}` to `{"status": "okay"}` and push.
The **Run tests** step fails, the deploy step is skipped, and your live site stays as it was.
Change it back and push again to fix it.

### Run the tests yourself
```bash
pip install pytest
pytest -v
```

## Bonus: CORS

**CORS** (Cross-Origin Resource Sharing) is a browser rule. A web page can only read data from a
*different origin* if that server says it's allowed.
An origin is protocol + domain + port: `http://localhost:5500` and `http://13.233.10.20:8000` are
different origins.

### See the problem
1. In `widget/index.html`, set `API` to your server, e.g. `http://13.233.10.20:8000`.
2. Serve the widget from your laptop (don't just double-click the file):
   ```bash
   cd widget
   python3 -m http.server 5500
   ```
3. Open http://localhost:5500 and click **Get a quote**. It's blocked!
   Press F12 and look at the **Console** to see the CORS error.
4. Now try `curl http://<your-public-ip>:8000/api/quote` in a terminal. It works!
   The API is fine. The *browser* is blocking the page from reading it.

### Fix it
Add this to `app.py`, just above the `@app.route("/")` line:
```python
@app.after_request
def allow_cors(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    return response
```
Push it, let CI/CD deploy it, and click **Get a quote** again. 🎉

`*` means *any website may read this API*. Real apps list specific origins instead, e.g.
`"http://localhost:5500"`.

## Routes
| URL | What it does |
|---|---|
| `/` | Homepage with your name and LinkedIn QR code |
| `/api/quote` | A random programming quote as JSON |
| `/health` | Health check: `{"status": "ok"}` |

## Don't forget: clean up
When you're done, go to **EC2 → Instances → Terminate instance** so you're not charged.
