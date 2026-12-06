# 🏏 Cricket Live Hub

A Streamlit app with two tabs:

- **Live Center**: live cricket scores from ESPNcricinfo's public live-scores feed, refreshed every 30 seconds. International and IPL matches are listed before domestic and club games. There's also a player for official, publicly available YouTube live streams.
- **HTML Viewer**: upload or paste an HTML file to preview it, view its source, download it, or open it in a new `about:blank` browser tab. It includes a **3D Cricket League** game template.

## Run locally

```bash
pip install -r requirements.txt
streamlit run streamlit_app.py
```

## Deploy

1. Push this folder to a public GitHub repository, including the `templates` folder and `multiplayer.py`.
2. Go to [share.streamlit.io](https://share.streamlit.io), sign in with GitHub, and click **Create app**.
3. Select the repository, branch `main`, and main file `streamlit_app.py`, then click **Deploy**.

## 3D Cricket League

A cartoon cricket game. It runs without an internet connection: its 3D engine (three.js r149) is bundled as `templates/three.min.js`, so keep that file next to the game and upload it with the rest of the `templates` folder. Pick an IPL team, choose how many overs and wickets to play, then take on the CPU (Easy, Medium or Hard) or a friend online.

| | Batting | Bowling |
|---|---|---|
| Keys | `Space` / click to swing · hold `←` `→` to aim · hold `↑` to loft · hold `↓` to defend | `A` `D` line · `W` `S` length · `Q` fast/spin · `F` bowl |
| Footwork (hold while batting) | `B` back foot (for short balls) · `F` front foot (for full balls) · `S` charge down the pitch in three big strides (great against spin) | |
| Moving across the crease | hold `L` (towards the leg side) or `R` (towards the off side) | |
| Running | after a hit, click **RUN** or press `Space` for each run (up to 4). A fielder has to pick the ball up and throw it at the nearer end. A batter is run out if the stumps are broken (a direct hit, or by the keeper or bowler) while they're short of the crease. (In online matches, running is automatic.) | |
| Reviews | click **DRS** or press `D` when a decision goes against you | same |

The game's **📖 How to play** screen on the main menu lists every control and rule.

**Umpire, DRS and no-balls:**
- **The umpire:** decides LBWs and catches behind the wicket, and gets about 85% of them right.
- **Reviewing a decision:** each side has two reviews per innings. A review is only lost when it fails: if the decision is overturned, or it's umpire's call, the side keeps it.
- **Caught-behind reviews:** these show a slow-motion close-up with an UltraEdge trace. A spike means the ball touched the bat, so it's out.
- **LBW reviews:** these show ball tracking. Pitching outside leg, or hitting the pad outside the line, is not out. Then the projected path decides it: hitting the stumps is out, just clipping the bails is umpire's call (the decision stands), and missing is not out.
- **No-balls:** about 4% of deliveries. A no-ball adds a run, the ball doesn't count, and the next ball is a free hit. Nobody is out off a no-ball or a free hit.
- **Online matches:** the umpire's decision is final; DRS is only in matches against the computer and in season mode.

### IPL season mode

**🏆 Play an IPL season** runs a full season with your account (sign in first). It's only available to signed-in players, because the season is saved to your account.

- **Format:** it follows the real IPL format. The ten teams are split into two groups of five, and each team plays 14 league matches (70 in all). The top four go to Qualifier 1, the Eliminator, Qualifier 2 and the Final, for 74 matches in all.
- **The table:** a win is worth 2 points. A tied match goes to a Super Over. Teams level on points are separated by net run rate.
- **Your matches:** you play every match your team is in, or can let the computer simulate one.
- **Everyone else's matches:** these are simulated, using each team's approximate all-time IPL win rate plus a home advantage.
- **Saving:** the season is saved after every match. If you leave mid-match, that match doesn't count, and you carry on from your last finished one.

### Online play

Online multiplayer is built into the app. Everything is stored in **`cricket_multiplayer.db`**, a SQLite file the app creates next to `streamlit_app.py`:

| Table | What it holds |
|---|---|
| `users`, `sessions` | Player accounts (username, plus a salted and hashed password) and sign-in tokens |
| `rooms`, `room_players` | Match rooms with 5-letter codes, and who's in each one |
| `events` | The messages the two games send each other: every delivery and result |
| `seasons` | Each player's IPL season in progress (fixtures, results and playoffs) |

How it fits together:

- **The game:** `templates/cricket_league_3d.html`.
- **The bridge:** the game's **▶ Play in new tab** button is a small Streamlit component (`templates/index.html`). It opens the game, and the game sends its online requests through it.
- **The server side:** `streamlit_app.py` passes each request to `multiplayer.py`, which reads and writes the database.

Because it all runs inside the Streamlit app, **anyone who can open the deployed app, anywhere, can play**.

**To play a friend:**

1. Both players open the app (for example, your Streamlit Cloud link) and click **▶ Play in new tab** on the game card.
2. Each player clicks **Play online** and creates an account (or signs in).
3. One player clicks **Create a room** and shares the 5-letter code. The other types it in and clicks **Join**. The host then clicks **Start match**.

**Good to know:**

- **Keep the app's tab open** while you play online, because the game talks to the database through it.
- **Seeing the accounts (admin only).** The game's home screen has an **Accounts** link. Enter the admin code to see every account and saved IPL season, and to download the database file. The app keeps only a SHA-256 fingerprint of the code, never the code itself, and after 5 wrong codes it refuses for 60 seconds. Passwords are never shown.
- **Accounts can be wiped on Streamlit Community Cloud.** Its disk isn't permanent, so the database is wiped whenever the app restarts or is redeployed, and players then need to create accounts again. Run the app on your own computer or server to keep accounts permanently.
- **`cricket_multiplayer.db` isn't uploaded to GitHub.** It's listed in `.gitignore`.

## Sounds

The game's sounds are real recordings, built into `templates/cricket_league_3d.html` so it works offline:

- **Bat hitting the ball:** cut from "Cricket ball hitting bat and crowd people" on [Pixabay](https://pixabay.com/sound-effects/) (Pixabay Content License). The same recording is used, re-pitched, for the ball bouncing and for the ball hitting the stumps.
- **Applause:** "Applause i.ogg" from [Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Applause_i.ogg) (public domain).

## Data sources

- Scores: `https://static.cricinfo.com/rss/livescores.xml` (free, public RSS feed)
- Streams: only official, publicly embeddable YouTube streams. Paid broadcasts are not included.
