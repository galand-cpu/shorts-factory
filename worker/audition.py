"""Audition: several invented voices per character read the same natural lines. Runs in the Qwen environment.
  python audition.py <folder>   -> <folder>/<role>-<n>.wav + audition.json"""
import gc, json, sys
from pathlib import Path

import numpy as np
import soundfile as sf
import torch

import flow_say as f
import qwen_say as q

HOW = ("Studio quality recording, close microphone, no background noise. Speaks like a real person talking to a friend, never like someone reading aloud: "
       "words run together, natural breaths, small pauses, pitch rises and falls with the meaning.")
ROLES = {
 "ntm_narrator": ("You know that feeling when you walk into a room, and completely forget why? Yeah. That's not your memory failing. Your brain just closed a chapter... and it took your reason with it.", [
    "Female, early thirties, North American accent. Warm, low, intimate storyteller with a wry half smile.",
    "Female, mid twenties, North American accent. Bright, curious, playful, like telling a friend a secret.",
    "Male, mid thirties, North American accent. Relaxed, smooth, slightly amused late-night storyteller, medium-low voice.",
    "Male, late forties, British accent. Dry, witty, gentle nature documentary presenter."]),
 "ntm_him": ("Okay, so, I waved at her. And she wasn't waving at me. She was waving at the guy behind me! So now, obviously... I have to move to another city.", [
    "Male, late twenties, North American accent. Ordinary likeable guy, a bit anxious, comic timing, medium voice.",
    "Male, early thirties, North American accent. Dry, tired, deadpan sitcom lead with a slightly husky voice.",
    "Male, mid twenties, North American accent. Energetic, boyish, quick talker who laughs at himself."]),
 "ntm_her": ("Wait, wait, hold on. You told her that? To her face? Oh no. No, no, no. Okay... what did she say?", [
    "Female, late twenties, North American accent. Quick, expressive, warm best friend, trying not to laugh.",
    "Female, early thirties, North American accent. Calm, sarcastic, slightly raspy voice, dry humour.",
    "Female, mid twenties, North American accent. Soft, sweet, genuinely shocked, youthful voice."]),
 "ntm_brain": ("Breaking news! He waved back. I repeat, he waved back! Okay, nobody panic. ...I'm panicking. Why did we do that? Why do we ever do anything?", [
    "Male cartoon character, high, nasal, frantic, funny, talks fast and dramatically.",
    "Male, forties, over-the-top breaking news anchor, deep dramatic voice that keeps cracking into panic.",
    "Small excitable cartoon creature, squeaky, breathless, adorable and anxious."]),
 "cpf_narrator": ("Two pallets. Same white pellets. Same price, almost. One of them was about to shut down the whole line... and the only clue was printed on the bag.", [
    "Male, mid forties, North American accent. Deep, calm, serious true crime narrator, quiet authority.",
    "Male, late fifties, North American accent. Gravelly, seasoned, unhurried, like an old investigator remembering a case.",
    "Female, early forties, North American accent. Low, cool, precise investigative journalist.",
    "Male, mid thirties, British accent. Crisp, low, controlled documentary narrator with quiet tension."]),
 "cpf_buyer": ("Don't sign for that pallet. Look closer. That bag says P P. The order says P E. So before anyone opens it... tell me how it got here.", [
    "Female, late thirties, North American accent. Calm, sharp, professional buyer, slightly sceptical, low voice.",
    "Female, mid forties, North American accent. Direct, no-nonsense, confident, a little weary.",
    "Male, early forties, North American accent. Level-headed, precise, quietly firm procurement manager."]),
 "cpf_plant": ("Line four's down again. Third time this week. And every time, somebody tells me it's the machine. It's not the machine.", [
    "Male, late fifties, North American accent. Gruff, gravelly, tired factory plant manager, blunt.",
    "Male, mid forties, North American accent. Strong, deep, frustrated but controlled shift supervisor.",
    "Male, early thirties, North American accent. Straightforward, quick, practical machine operator."])}


def main(folder):
    d, rows = Path(folder), []
    d.mkdir(parents=True, exist_ok=True)

    def best(name, text, make):
        n, keep = len(text.split()), None
        for t in range(3):
            torch.manual_seed(2100 + 31 * t)
            w, sr = make(int(12.5 * (5 + n * .9)))
            w = np.asarray(w[0], dtype="float32")
            e, p = q.miss(text, q.heard(w, sr)), f.flow(w, sr)
            e += .5 if len(w) / sr > 4 + n * .65 else 0
            score = -max(0, e - .06) * 100 + min(p, 12)      # right words first, then the livelier take
            if keep is None or score > keep[0]:
                keep = (score, w, sr, e, p)
        sf.write(str(d / f"{name}.wav"), keep[1], keep[2])
        rows.append({"name": name, "off": round(keep[3], 2), "pitch_move": keep[4], "sec": round(len(keep[1]) / keep[2], 1)})
        print(rows[-1], flush=True)
    m = q.load("Qwen3-TTS-12Hz-1.7B-VoiceDesign")
    for role, (text, voices) in ROLES.items():
        for i, v in enumerate(voices, 1):
            best(f"{role}-{i}", text, lambda k: m.generate_voice_design(text=text, language="English", instruct=f"{v} {HOW}", max_new_tokens=k))
    del m
    gc.collect()
    m = q.load("Qwen3-TTS-12Hz-1.7B-CustomVoice")
    for role, how in (("ntm_narrator", "Warm, amused, like telling a friend a secret."), ("cpf_narrator", "Low, serious, quiet tension, true crime narrator.")):
        for sp in ("Ryan", "Aiden"):
            text = ROLES[role][0]
            best(f"{role}-{sp}", text, lambda k: m.generate_custom_voice(text=text, speaker=sp, language="English", instruct=f"{how} Natural, not reading aloud.", max_new_tokens=k))
    (d / "audition.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1])
