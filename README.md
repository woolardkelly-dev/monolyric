<p align="center">
  <img src="assets/logo.svg" width="96" height="96" alt="Monolyric logo, an M made of sound-level bars">
</p>

<h1 align="center">Monolyric</h1>

<p align="center">
  <b>Your voice, from a script.</b><br>
  Record a short clip of your voice, type what you want said, and it makes the audio.<br>
  It runs in Docker on your own computer, so your voice and scripts never leave it.
</p>

<p align="center">
  <a href="https://kellysworkbench.com/monolyric.html">Full write-up</a> ·
  <a href="https://kellysworkbench.com/monolyric/monolyric.zip">Download the zip</a> ·
  <a href="LICENSE">MIT license</a>
</p>

![Monolyric running on my server: voice and delivery on the left, the script in the big orange panel, and finished clips below](assets/screenshot.png)

## What it does

- **Records your voice.** Press Record on the page, or upload a file.
- **Saves voices.** Name a sample once, then pick it from a list.
- **Three deliveries.** Natural, Calm and Dramatic, with sliders for emotion and pace.
- **Handles long scripts.** It splits them at the ends of sentences and joins the parts into one clip.
- **Keeps your clips.** The last 20 are on the page to play, download or delete. Tick several to delete them together.
- **Estimates the wait.** After the first clip, it shows about how long your script will take.

## What you need

- Docker with Docker Compose
- A 64-bit Intel or AMD computer with 16 GB of memory. Monolyric uses about 5 GB while it's running.
- About 10 GB of free disk space
- Internet for the install and first start, which download the app's parts and the voice model (about 3 GB)

No graphics card needed. It runs on the processor. On my Ryzen 5 2600 a short sentence takes about 40 seconds, and the first clip after a restart is the slowest.

## Install

```
git clone https://github.com/woolardkelly-dev/monolyric.git
cd monolyric
docker compose up -d --build
```

Wait a few minutes, then open http://localhost:7861 on the same computer. If the page doesn't open, `docker logs monolyric` shows what it's doing.

## Use it

1. Press **Record** and talk normally for 10 to 20 seconds, in a quiet room with no music. Or upload a recording.
2. Give it a name and press **Save voice** so you can pick it next time.
3. Type your script, pick **Natural**, **Calm** or **Dramatic**, and press **Make the clip**. **Stop** ends it after the part it's working on.

Clips are saved in the `output` folder, each with a text file of its script. Voices are in the `voices` folder. English only.

## Open it from other devices

Monolyric has no login, so out of the box it only answers on the computer it runs on. To reach it from your home network, change `127.0.0.1:7861:7860` to `7861:7860` in `compose.yaml` and run `docker compose up -d`. Everyone on your network can then use it, saved voices included. Don't open it to the internet.

Browsers only allow the microphone on `localhost` or an https address. To record from another device, put Monolyric behind a reverse proxy with HTTPS on your home network (I use one on my server). Without that, upload a recording from other devices instead.

## Stop or remove it

`docker compose down` stops it. Delete the folder to remove your clips, voices and the voice model. On Linux you'll need `sudo`, because the container creates those files as root.

## Use it fairly

Only clone your own voice, or the voice of someone who said yes. Chatterbox adds an inaudible watermark to every clip that marks it as AI. YouTube and other sites may ask you to label AI voices.

## License and credits

Monolyric is free under the MIT license. You can use it, change it and share it.

- The voice model is [Chatterbox](https://github.com/resemble-ai/chatterbox) by Resemble AI (MIT license).
- The page is built with [Gradio](https://www.gradio.app/).
- The font is Geist (SIL Open Font License).

Both licenses are in the `licenses` folder.

---

Made by Kelly at [Kelly's Workbench](https://kellysworkbench.com). More builds are on [my profile](https://github.com/woolardkelly-dev).
