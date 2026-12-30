# 🏏 Cricket Live Hub

A Streamlit app with two tabs:

- **Live Center**: live cricket scores from ESPNcricinfo's public live-scores feed, refreshed every 30 seconds. International and IPL matches are listed before domestic and club games. There's also a player for official, publicly available YouTube live streams.
- **HTML Viewer**: upload or paste an HTML file to preview it, view its source, download it, or open it in a new `about:blank` browser tab. It includes a **3D Cricket League** game template and the **Cricket Scorer** for real matches.

## Run locally

```bash
pip install -r requirements.txt
streamlit run streamlit_app.py
```

## Deploy

1. Push this folder to a public GitHub repository, including the `templates` and `scorer` folders, `multiplayer.py` and `turso_store.py`.
2. Go to [share.streamlit.io](https://share.streamlit.io), sign in with GitHub, and click **Create app**.
3. Select the repository, branch `main`, and main file `streamlit_app.py`, then click **Deploy**.

## 3D Cricket League

A cartoon cricket game. It runs without an internet connection: its 3D engine (three.js r149) is bundled as `templates/three.min.js`, so keep that file next to the game and upload it with the rest of the `templates` folder. Pick an IPL team, choose how many overs and wickets to play, then take on the CPU (Easy, Medium or Hard) or a friend online.

| | Batting | Bowling |
|---|---|---|
| Keys | `Space` / click to swing · hold `←` `→` to aim · hold `↑` to loft · hold `↓` to defend | `A` `D` line · `W` `S` length · `F` bowl |
| Each over | | pick fast, medium pace or spin, then the swing or spin (see below): press `1`–`4` or click |
| Footwork (hold while batting) | `B` back foot (for short balls) · `F` front foot (for full balls) · `S` charge down the pitch in two big strides (great against spin) | |
| Moving across the crease | hold `L` (towards the leg side) or `R` (towards the off side) | |
| Running | after a hit, click **RUN** or press `Space` for each run (up to 4). A fielder has to pick the ball up and throw it at the nearer end. A batter is run out if the stumps are broken (a direct hit, or by the keeper or bowler) while they're short of the crease. The batters can start running before a catch is taken; the runs don't count if the catch is clean, but they do off a no-ball. When the computer bats it runs too, judging each run by where the ball is and who's going to field it (more carefully on Hard, more riskily when it needs quick runs or in the last over), and now and then it goes for one that isn't there, so you can run it out. A batter who's going to be close dives for the crease. A close run out (within a few centimetres) is given **OUT** or **NOT OUT** by the on-field umpire, who can get it wrong (more often the closer it is). The side it goes against can review it like an LBW (DRS button or `D`; the computer reviews too, and a failed review is lost): a slow-motion replay from the bowler's end of those stumps, with the throw coming in, the batter diving and sliding for the line and the bails coming off, a pause on the moment they come off (bat "x cm short" or "in by x cm"), then the decision. The bowler fields as well: return catches (caught and bowled) and stopping hits back past them. Online, the batting player calls the runs; the other player sees each run, the throw, the dive, the umpire's decision, any review and the result a moment later. | |
| Reviews | click **DRS** or press `D` when a decision goes against you | same |

**Shots.** The batter picks the stroke from your keys, footwork and timing, and the length of the ball:

| Kind | Shot | How to play it |
|---|---|---|
| Defensive (hold `↓`) | Front-foot defence | `F` (or a full ball): the bat comes down nearly upright, its toe by the front pad |
| | Back-foot defence | `B` (or a short ball): standing tall, hands high, bat angled at about 45° |
| | Flick defence | `↓` plus `←` or `→`: a soft turn of the wrists that drops the ball to that side |
| Classic (no `↑`) | Straight drive | `F` and aim straight: fast along the ground, often four |
| | Cover drive | `F` and aim to the off side |
| | Flick | aim to the leg side: whipped off the pads, fast |
| | Scoop | `B` and swing slightly late: lapped over the keeper's head for four |
| | Cut | a short, wide ball aimed square on the off side |
| Attacking (hold `↑`) | Helicopter | `F` or `S` against a yorker or full ball: a big whirl of the bat finishing over the head |
| | Slog | `F` or `S` against a good length: slightly cross-batted, straight down the ground |
| | Slog sweep | `↑` plus `←` or `→` against a good length or yorker: six with perfect timing, otherwise usually caught |
| | Upper cut | a short ball aimed to the off side: in the air over point |
| | Big scoop | `B` and swing slightly late: six over the keeper, or a mishit that's caught |

**Tutorial.** New players see a quiet "New here? Take the quick tutorial" hint on the home screen, which they can hide with ×, and the 🎓 Tutorial button has a green dot until they've tried it. It's a practice match with a coach panel that teaches one thing at a time, and each step only moves on once you've done it in the game: swinging, timing, aiming, lofting, defending, running, front-foot, back-foot and step-down footwork, then picking a bowler, aiming and bowling. The shot combinations and DRS are explained along the way. You can skip it at any point, and replay it from **🎓 Tutorial** on the home screen. The computer waits while an explanation is on screen, and getting out never ends the practice.

**How the strokes look.** Each stroke is animated from the feet up. The feet stay planted on the crease: the front foot strides out while the batter stays tall, and a sweep goes down on the back knee. The hips and shoulders turn through the shot, the back foot pivots up onto its toe on the follow-through, and the big hits clear the front leg out of the way. Every stroke is one smooth swing with the bat travelling in a single direction, so it never flicks from one side to the other. The cut and pull are flat horizontal arcs, drives and big hits finish with the bat up in front and leaning away from the helmet, and after the finish the bat retraces its path back to the stance. The strokes are keyed so that the bat stays clear of the body, helmet and pads. A gentle safety check nudges it by a few degrees if a footwork combination would bring it close. The strokes are the same against the CPU, in season mode and online.

**Bowling.** At the start of each of your overs you pick the kind of bowling, then the variation, then your field. All three stay the same for the whole over, as for a real bowler.

| Field | Set-up | Good for |
|---|---|---|
| 🔥 Attacking | Two slips and a gully, 8 fielders in the ring, only fine leg deep | Edges and catches, but gaps for boundaries |
| ⚖️ Balanced | One slip, four in the ring, four on the boundary | The usual field (the computer always bowls to this) |
| 🛡️ Defensive | No slips, seven on the boundary | Saving boundaries; easy singles |

In online matches the field you pick is sent with each ball, so both players see the same fielders.

| Kind | Speed | Variations |
|---|---|---|
| ⚡ Fast | 138–152 km/h: reaches the batter in 0.4 s (at 138) down to 0.3 s (at 152) | Inswing, outswing, reverse inswing, reverse outswing. Any length from full to short, but no yorkers |
| 🎯 Medium pace | 118–132 km/h | The same; swings the most, and can bowl any length |
| 🌀 Spin | 78–94 km/h | Off spin and the googly (turn into a right-handed batter), leg spin and the doosra (turn away) |

- **Swing:** the ball curves in the air and still pitches where you aimed. Conventional swing is strongest with a new ball and fades as it gets older. Reverse swing comes late and sharp, and only works once the ball is old (after about 10 overs).
- **Spin:** spinners drift the ball a little in the air, then it turns off the pitch.
- **Sixes:** how far a hit in the air goes is proportional to the timing (dead on = furthest), and the faster the ball the further it flies off the bat, so a slightly mistimed hit that would be caught on the rope off a spinner can clear it off a fast bowler. The bowling also caps it: only fast bowling can be hit right out of the ground; off medium pace a six reaches the top tier at most, and off spin only the lower tier.
- **The computer's bowlers:** each over the computer picks fast, medium pace or spin at random (never the same kind three overs running) and sticks to one variation for the over. The quicks go for reverse swing with an old ball. On **Hard** they bowl their toughest deliveries: near top speed, tight lines just outside off stump, mostly a nagging good length (bouncers from the quicks, yorkers from the others), reverse swing whenever the ball is old, and the spinners bowling their mystery ball (googly or doosra).
- **The computer's batters:** on **Hard** they time the ball much better. They leave anything clearly wide of off stump, block good balls at the stumps, dig out full ones, and hit the loose ones (short, overpitched or on the pads) in the air more often.
- **Fielding:** the fielders on the boundary are set to save the four and rarely let a hard-hit ball through. If a ground ball is racing past a fielder who's close enough, they throw in a full-length dive to stop it (**WHAT A STOP!**), then get up and throw it in. A ground ball that comes straight at a fielder never runs through them: even after a fumble they get their body behind it. The boundary is a padded cushion in muted colours, and the grass stops at the rope (a dark grey surround runs from there to the boards).

**Computer field settings.** The computer picks a field for each over it bowls, attacking, balanced or defensive, at random but leaning on the match situation: attacking in the powerplay or when it's close to bowling you out, defensive at the death or when you need big runs. A message shows when it changes the field. Match results use the short team name, for example *MI won by 12 runs*.

**Match scenarios.** The home screen's **Match scenarios** button drops you into the end of a 20-over chase, picked at random: batting (for example *3 overs left and 32 runs to win, 6 wickets in hand*) or bowling (*6.2 overs left and 66 to defend*). Click **Reroll** for another one. It uses your team and difficulty from Play vs CPU, and comes with a believable scorecard for the overs already played. Afterwards you can try the same scenario again or roll a new one. Scenarios are practice: they don't count towards the win-probability model or the match-win achievements.

**Timing bar.** After every swing a bar under the timing word shows exactly when you hit it: the perfect zone in the middle, good on either side, and edges at the ends, with a marker for your swing and how many milliseconds early or late it was. The zones are that ball's real windows, so they're wider when you defend or pick the right footwork.

**Scorecard and wagon wheel.** At the innings break and at the end of the match, open **📊 Scorecard & wagon wheel** for each innings: the batting (how out, runs, balls, 4s, 6s, strike rate), extras, the bowling (overs, runs, wickets, economy) and a wagon wheel of every scoring shot, coloured by runs, with the bowler at the top and the leg side on the right.

**👤 Account.** The button at the top right of the home screen opens your account: your online rank and record, with progress to the next rank, and 607 achievements in six tiers: **Beginner** (79), **Intermediate** (123), **Expert** (126), **Pro** (118), **Master** (111) and **Legend** (50). Legend is for the extremely hard ones, for example 100,000 runs, 5,000 wickets, 100 wins in a row, six sixes worth 36 in an over, 10 wickets for one bowler, 400 with one batter, or 200 against the computer on Hard. Each tier has its own tab showing how many are done, with unlocked ones first and then the closest to unlocking. Many come in numbered ladders (for example *Run Scorer I* to *XX*, from 50 to 50,000 runs). They cover career totals (runs, fours, sixes, singles, balls faced, perfect shots, wickets of each kind, dot balls, maidens, wins on each difficulty, online and IPL wins), bests in one match (highest score, team total, runs off an over, bowling figures, winning margin, biggest chase) and the longest winning streak. The ones that count up show a progress bar. When several unlock at once, one message lists them. Achievements belong to the account that earned them: each signed-in account has its own on the computer, guests have their own, and switching accounts shows only that account's achievements. When you're signed in they're also saved to your account (merged both ways, never taken away, and counters keep the higher total), so they follow you to any computer.

The game's **📖 How to play** screen on the main menu lists every control and rule.

**⚙️ Options** (on the main menu, saved on each computer) lists every setting by section. Each is written as a statement, with a switch, or a slider from one end to the other (for example Slower / Normal / Faster). A changed setting is tagged "changed", and **Put every setting back to normal** resets them all.

- **Bowling:** one type of ball for the whole over (off means you choose before every ball), pace speed, spin speed, swing, turn, no-balls, free hits, wides, and the computer setting its field.
- **Batting:** timing window (Strict / Normal / Forgiving), the timing text, the timing bar, the pitch marker, and milestone celebrations.
- **Running:** running speed, the computer's batters running, and batters diving for the crease.
- **Fielding:** catching skill, fielders diving, catches on the rope, the bowler fielding, and direct hits.
- **Umpiring and DRS:** reviews per innings (None to 3), umpire accuracy, and close run-outs going to the on-field umpire.
- **Match:** super over on a tie, and changing weather.
- **Camera and screen:** the camera following the ball, field-change messages, and the win probability bar.
- **Sound:** on/off and volume.

Bowling, batting, running, fielding, umpiring and match settings only apply to games against the computer. Online matches and the tutorial always use the standard rules.

**Graphics**, with only one of these on at a time:

- **Advanced graphics:** a sharper picture, a smooth rolled pitch, finer grass, bigger shadows and the detailed crowd everywhere. It needs a fast computer and may cause lag.
- **The stadium (standard and Advanced graphics):**
  - Separate named stands, divided by concrete walls, with stairwell towers behind them.
  - Roof masts with cables.
  - Stepped concrete seating with stairways.
  - A panelled roof with trusses and catwalk lights, and an LED band along its edge.
  - Lattice floodlight pylons and a paved walkway in front of the stands.
- **Standard:** about 8% of the crowd is left out to make up for the extra stadium detail.
- **Advanced graphics only:** the full crowd, plus a city of glass towers beyond the stadium. A part of the city that's off screen or hidden behind the stands isn't drawn.
- **Reduce lag:** leaves out about 40% of the crowd, the shadows, clouds and flags, and half the rain, and draws at a lower resolution.
- With both off, the game looks as before.

**Umpire, DRS and no-balls:**
- **The umpire:** decides LBWs and catches behind the wicket, and gets about 85% of them right.
- **Reviewing a decision:** each side has two reviews per innings. A review is only lost when it fails: if the decision is overturned, or it's umpire's call, the side keeps it.
- **Caught-behind reviews:** these show a slow-motion close-up with an UltraEdge trace. A spike means the ball touched the bat. It's out only if the replay shows the ball deflecting off the bat and carrying to the fielder; if it hits the ground first (a bump ball), it's not out.
- **LBW reviews:** these show ball tracking, including how many degrees the ball swung or spun. Pitching outside leg, or hitting the pad outside the line, is not out. Then the projected path decides it: hitting the stumps is out, just clipping the bails is umpire's call (the decision stands), and missing is not out.
- **No-balls:** about 4% of deliveries. A no-ball adds a run, the ball doesn't count, and the next ball is a free hit. Nobody is out off a no-ball or a free hit.
- **Online matches:** DRS works the same way. The player the decision went against has 5 seconds to review; both screens then play the same review and reach the same verdict.

### IPL season mode

**🏆 Play an IPL season** runs a full season with your account (sign in first). It's only available to signed-in players, because the season is saved to your account.

- **Format:** it follows the real IPL format. The ten teams are split into two groups of five, and each team plays 14 league matches (70 in all). The top four go to Qualifier 1, the Eliminator, Qualifier 2 and the Final, for 74 matches in all.
- **The table:** a win is worth 2 points. A tied match goes to a Super Over. Teams level on points are separated by net run rate.
- **Your matches:** you play every match your team is in, or can let the computer simulate one.
- **Everyone else's matches:** these are simulated, using each team's approximate all-time IPL win rate plus a home advantage.
- **Season stats:** the 🟠 **Orange Cap** (most runs, with highest score and strike rate) and 🟣 **Purple Cap** (most wickets, with best figures and economy) tables show the top five. Your own matches add the real scorecards; simulated matches give the players believable scores that add up to the match totals. Your team's players are highlighted.
- **Saving:** the season is saved after every match. If you leave mid-match, that match doesn't count, and you carry on from your last finished one.

### Online play

Online multiplayer is built into the app. Everything is stored in **`cricket_multiplayer.db`**, a SQLite file the app creates next to `streamlit_app.py`:

| Table | What it holds |
|---|---|
| `users`, `sessions` | Player accounts (username, plus a salted and hashed password) and sign-in tokens |
| `rooms`, `room_players` | Match rooms with 5-letter codes, and who's in each one |
| `events` | The messages the two games send each other: every delivery and result |
| `seasons` | Each player's IPL season in progress (fixtures, results, playoffs and the Orange / Purple Cap stats) |
| `achievements` | Each player's unlocked achievements and when they were unlocked |

How it fits together:

- **The game:** `templates/cricket_league_3d.html`.
- **The bridge:** the game's **▶ Play in new tab** button is a small Streamlit component (`templates/index.html`). It opens the game, and the game sends its online requests through it.
- **The server side:** `streamlit_app.py` passes each request to `multiplayer.py`, which reads and writes the database.

Because it all runs inside the Streamlit app, **anyone who can open the deployed app, anywhere, can play**.

**To play a friend:**

1. Both players open the app (for example, your Streamlit Cloud link) and click **▶ Play in new tab** on the game card.
2. Each player clicks **Play online** and creates an account (or signs in).
3. One player clicks **Create a room** and shares the 5-letter code. The other types it in and clicks **Join**. The host then clicks **Start match**.
4. The coin is tossed, and whoever wins it chooses to bat or bowl first. If they haven't chosen after 20 seconds, they bat.

**Good to know:**

- **Keep the app's tab open** while you play online, because the game talks to the database through it.
- **Ranks.** Your online wins give you a rank, shown next to your name in the lobby and on both players' cards in a match room: 🌱 Beginner (0–9 wins), 📈 Advancing (10–24), ⭐ Pro (25–49) and 👑 Elite (50+). The lobby shows how many more wins you need for the next rank, and a message pops up when you rank up.
- **Disconnecting forfeits the match.** If your opponent's game stops checking in for 25 seconds during a match (they closed the tab or lost their connection), you're told they left and the match counts as a win on your record. The player who dropped out gets a loss once their game reconnects. If the match had already finished, nothing extra is counted.
- **Seeing the accounts (admin only).** The game's home screen has an **Accounts** link. Enter the admin code to see every account and saved IPL season, and to download the database file. The app keeps only a SHA-256 fingerprint of the code, never the code itself, and after 5 wrong codes it refuses for 60 seconds. Passwords are never shown. A **Status** column shows who's online right now and what they're doing (in the menus, playing vs CPU, a season match, a scenario, online, and so on), or when they were last seen; **Refresh** updates it. While a player is signed in, their game checks in every 45 seconds, and anyone heard from in the last 2 minutes counts as online. This is kept in the app's memory only (nothing extra is saved), so after a restart everyone shows as offline until their game next checks in.
- **Accounts are only permanent with Turso.** Streamlit Community Cloud's disk isn't permanent, so without Turso the local database is wiped whenever the app restarts or is redeployed. See [Keeping accounts permanently (Turso)](#keeping-accounts-permanently-turso). The Accounts screen shows where accounts are stored.
- **`cricket_multiplayer.db` isn't uploaded to GitHub.** It's listed in `.gitignore`.

### Keeping accounts permanently (Turso)

With [Turso](https://turso.tech) (a hosted, SQLite-compatible database) set up, accounts, sign-ins and IPL seasons are stored there and survive restarts. Match rooms and in-match messages stay in the local file, because they're only needed during a match and online play needs them fast. Without Turso, everything works as before from the local file.

1. **First, back up the current accounts:** open **Accounts** in the game, enter the admin code and click **Download the database (.db)**. Adding the secrets switches the app to Turso, which starts empty.
2. Create a Turso account and a database. Pick the location closest to where your app runs (Streamlit Community Cloud runs in the US).
3. Get the database URL (`libsql://…turso.io`) and create an auth token for it, in the Turso dashboard or with the CLI: `turso db show <name> --url` and `turso db tokens create <name>`.
4. On Streamlit Cloud, open your app's **Settings → Secrets** and add:

   ```toml
   TURSO_DATABASE_URL = "libsql://your-database-your-name.turso.io"
   TURSO_AUTH_TOKEN = "your-token"
   ```

   To run it on your own computer, put the same two lines in `.streamlit/secrets.toml`. That file is in `.gitignore`, so the token never goes to GitHub.
5. **Bring the existing accounts across (once):** with the secrets in `.streamlit/secrets.toml` on your computer, run `python turso_import.py path/to/cricket_multiplayer.db`. It only adds accounts (skipping usernames already on Turso), copies their sign-ins and seasons, and never changes the .db file.

## Cricket Scorer

The HTML Viewer's **Templates** list has a **📋 Cricket Scorer** card next to the game, for scoring **real** matches. Tap **Open scorer** and it opens in a new tab, ready to use on a phone. Matches and video are saved on the device you score on.

- **Setting up a match:** one question per screen, tapping **Next** after each: the two team names (or tap a recent team), overs, players per side, **the toss** (the second team calls heads or tails, a coin flips, and you tap whether the winner bats or bowls first), and whether to record video.
- **Players are typed in as they come in:** at the start you type the two opening batters and the opening bowler; after a wicket, the new batter; at each new over, tap a bowler who has bowled already or type a new one. Names used before (in this match or with this team) are suggested as you type.
- **Recording:** with video on, the camera fills the screen. A slim bar along the top shows the score, overs, batters and bowler, with Undo and the menu; one row along the bottom has 0, 1, 2, 3, 4, 6, W and ＋ (wides, no-balls, byes, leg byes, 5 and 7). Each ball's result pops up briefly. The ⋯ menu has the scorecard, ⭐ keep the last ball, swap the batters, the full scoreboard view, and the wagon-wheel question (off by default when recording).
- **Scoring:** big buttons for 0–6, wides, no-balls, byes, leg byes and wickets (bowled, caught, LBW, run out, stumped, hit wicket, retired), and **↶ Undo**. Strike changes, overs, free hits, the target and required rate are handled for you; ⇄ swaps the batters if needed. The bowler of the last over can't bowl the next one, and nobody can bowl more than a fifth of the overs. Tap a batter's RHB/LHB tag to change which hand they bat with.
- **Wickets:** choose how the batter was out from a dropdown, then the fielder if needed.
- **DRS:** set the reviews per team in setup (0–5 per innings, default 2). Each team's reviews remaining show as gold dots on the scoreboard. The last ball can be reviewed before the next one: tap **Review** on the scoreboard, **DRS** at the top of the recording screen, or **Review this decision** in the New batter or next-bowler box.
  - **The review screen:** the replay takes up most of the screen, with one row of controls under it (play, frame by frame, scrub, 1× / 0.5× / 0.25×, zoom). Below that are the UltraEdge question and the decision buttons. **Details** opens the tracking steps and results, the ball and the reviews left. With the phone on its side, the panel moves to the right of the video.
  - **Ball tracking (LBW):** by hand, by default. Tap the top and bottom of the far stumps, then find the frame where the ball pitches and tap it, then the frame where it hits the pad. The hint over the video says which step you're on. The predicted path is drawn on the replay, with Pitching / Impact / Wickets results and a view of the stumps under **Details**. **🎯 Track the ball automatically** (under Details) instead plays the replay through once, finds the ball in each frame and fits its flight. This works best when the clip was filmed from behind the bowler's arm with the far stumps on the recording screen's **FAR STUMPS HERE** guide, and the phone kept still. With no video, tap the two points on a pitch map. It's an estimate, not real Hawk-Eye.
  - **Sharper clips:** the camera records in full HD (1920×1080, 8 Mbps) where the phone allows it, with continuous focus, so zoomed replays stay clear.
  - **UltraEdge:** no sound. The replay opens zoomed in 2× on the spot just above the far stumps on the guide, where the bat should be. Each tap zooms in further (2× → 4× → 8×) and brings the tapped spot to the middle; a tap at 8× zooms back out. Drag to move, and step frame by frame. Then mark edge / no edge (or, for a stumping, behind the line / out of the crease).
  - The third umpire (you) picks **OUT**, **NOT OUT** or, for LBW, **UMPIRE'S CALL**, with a suggested answer highlighted. An unsuccessful review is lost, umpire's call keeps it, and **↶ Undo** takes a review back. Reviews are listed on the scorecard, and reviewed balls are added to the highlights.
- **Wagon wheel:** after a scoring shot, tap where it went (or skip). This is on by default without video; turn it on from the ⋯ menu when recording.
- **Scorecard:** batting, bowling, extras, fall of wickets, the wagon wheel (tap a batter to see only theirs) and every ball, over by over. **Share** sends a text summary.
- **Video (optional):** prop the phone up behind the bowler's arm. Every ball gets its own clip: tap **● Start recording** as the bowler runs in and **■ Stop recording** once the ball is dead, then tap the score. The clip is attached to that ball. The score buttons are paused while recording. **↻ Redo** records the ball again, and **↶ Undo** gives the clip back so you can re-score it. You can also score a ball without recording it. A recording left running stops itself after 3 minutes.
  - **⭐ Highlights only** (the default) keeps wickets, 4s, 6s, fifties and hundreds, the last ball and any ball you ⭐ star, and deletes the other clips as you go. The last 6 balls' clips are kept for a while so you can still star them.
  - **🎥 Every ball** keeps every ball's clip (about 5 MB each). **🚫 No video** scores only.
  - Watch any ball from the scorecard, **▶ Play all** the highlights, or **⬇ Save** a clip or the whole reel (with the score on screen) to the phone's gallery or the share sheet.
  - **🗑 Delete this match's video** frees the space and keeps the scorecard.
- **On the home screen (optional):** in the scorer's tab, use the browser's **Install** / **Add to Home Screen** to give it its own icon. After it has been opened once, it also opens with no signal, which helps at grounds.

How it's built: the files are in the `scorer` folder. `scorer/index.html` is the **Open scorer** button (a small Streamlit component, like the game's Play button), and `scorer/app.html` is the scorer. The button opens the scorer from the app's own address rather than a blank tab, because a page in a blank tab can't save anything on the device or use the camera. `scorer/sw.js` keeps the scorer's files for offline use; change its `VERSION` after editing the scorer so phones pick up the update. The scorer doesn't use accounts yet.

## Sounds

The game's sounds are real recordings, built into `templates/cricket_league_3d.html` so it works offline:

- **Bat hitting the ball:** cut from "Cricket ball hitting bat and crowd people" on [Pixabay](https://pixabay.com/sound-effects/) (Pixabay Content License). The same recording is used, re-pitched, for the ball bouncing and for the ball hitting the stumps.
- **Applause:** "Applause i.ogg" from [Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Applause_i.ogg) (public domain).

## Data sources

- Scores: `https://static.cricinfo.com/rss/livescores.xml` (free, public RSS feed)
- Streams: only official, publicly embeddable YouTube streams. Paid broadcasts are not included.
