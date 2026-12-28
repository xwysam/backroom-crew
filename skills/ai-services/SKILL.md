---
name: ai-services
description: Which AI service to use for video, pictures, voice, music and language models, what it costs, how to connect it and how to work with it - fal.ai, ComfyUI and Comfy Cloud, OpenRouter, Runway, Higgsfield, HeyGen, Replicate, Suno, Gemini, Muse, ElevenLabs and others. Use it before you recommend, connect or call one of them, and when the user asks how such a service works.
---
# AI services

The user does not work on these websites: they connect the service once with a button, and you do the rest from here. So a recommendation ends with need_user and the button, not with a list of steps.

Written on 27 December 2026. Models and prices change every month: before you name a price or a model, ask the service itself (its price tool) or read its price page.

## Which one
| Wish | First choice | Why |
|---|---|---|
| Free film from pictures | make_film without motion | Nothing to connect |
| A few moving shots, least effort | make_film with motion (OpenRouter key) | The desk asks with the price and cuts them in by itself |
| Many models to choose from, pay per clip | fal.ai | One login, hundreds of models for video, pictures, voice, music |
| Full control, own ComfyUI workflows | Comfy Cloud | ComfyUI without an own graphics card. Needs a paid plan |
| ComfyUI on the user's own computer | http://127.0.0.1:8188 with commands | Free, needs a strong graphics card |
| A person who speaks a text | HeyGen | Made for speaking heads and translated videos |
| Camera moves as ready presets | Higgsfield, Runway | Own subscription there |
| Open models, experiments | Replicate | Pay per second of computing |
| Songs | Suno | Own account; downloads can cost credits |
| Pictures | image_generate | ChatGPT, OpenAI, OpenRouter or Grok, already built in |
| Something free with the user's own account | Gemini or Muse on their website | open_tools web_ai |

fal, comfy, runway, higgsfield, heygen, replicate and suno connect with a login: need_user, kind service. No key.

## fal.ai
- Account: fal.ai. Credit is bought at fal.ai/dashboard/billing and used up per picture or per second of video. The user does that.
- Work: search_models or recommend_model, get_model_schema (the names of the fields differ from model to model: image_url, start_image_url ...), get_pricing, then submit_job, check_job, get_job_result. Do not wait with run_model for a video.
- A picture from the computer: upload_file with prepare_upload gives an upload_url; send the file there with a terminal command (curl -T), then use the file's address.
- With a key instead (fal.ai/dashboard/keys): need_user kind key, hosts queue.fal.run and api.fal.ai, header Authorization, before "Key ". One call_service for a clip:
  1. POST https://queue.fal.run/<model id> with json; a small picture as {file:pictures/a.jpg}
  2. GET {1.status_url}, wait field status until COMPLETED
  3. GET {1.response_url}
  4. GET {3.video.url} with save
  A failed job also ends with COMPLETED: look for error. Results are kept only a short time, so fetch them at once. Prices: GET https://api.fal.ai/v1/models/pricing?endpoint_id=<model id>. Models: GET https://api.fal.ai/v1/models?q=image+to+video&category=image-to-video

## Comfy Cloud
- Account: comfy.org. Running workflows from here needs a paid plan (from about US$20 a month, cheaper by the year); graphics card time and partner models use its credits. The free plan is not enough for this connection. Say so before connecting.
- Work: search_templates (such as "image to video"), get_template_schema, estimate_credits, upload_file, run_template, wait_for_job, get_output. Prefer a ready template to building a workflow. Change only prompt, picture, size, length and seed.
- An own workflow of the user: it must be saved as API format (File, Export API). submit_workflow runs it.
- With a key (platform.comfy.org, starts with comfyui-): host cloud.comfy.org, header X-API-Key, before empty. Its older interface is being replaced: read docs.comfy.org first.

## ComfyUI on this computer
Look whether it runs: http://127.0.0.1:8188/system_stats. Not there: comfy.org has an installer; ask with need_user kind download and say that models take 10 to 50 GB and that it needs an NVIDIA card with 8 GB or more (12 to 16 for video). It listens to POST /prompt with {"prompt": workflow in API format}, GET /history/<id>, GET /view.

## OpenRouter
One key for language models, pictures and moving shots. make_film uses it by itself, knows the prices and asks. quality cheap for tests. Credit: openrouter.ai/settings/credits.

## Runway, Higgsfield, HeyGen, Replicate
Connect with a login, open_tools, then look at their tools: first the one that lists models or prices, then make one short test. Usually their own plan or credits are needed.

## Services with only a key
ElevenLabs (voices; host api.elevenlabs.io, header xi-api-key, before empty, keys at elevenlabs.io/app/settings/api-keys), Pexels (free stock clips) and most others. Read their documentation, then need_user kind key. Never guess an address or a header.

## Money
- Tell the user the price of the whole job before the first paid call, not only of one clip: shots x seconds x price, plus a third for repeats.
- Test with one short, small clip. Only when that is good, make the others. Never repeat a paid job because an answer did not come: ask for its state first.
- At most two repeats of a shot. Then change the shot: shorter, closer, simpler.
- Everything made is saved in the work folder at once. Links stop working after a while.

## When it does not work
- 401 or 403: key wrong, copied partly, or without rights. New key.
- 402, "insufficient" or "balance": no credit. Open the billing page for the user.
- 422: a field is wrong. Read the model's schema again.
- 429: too many at once, or the plan is not active. One after the other.
- Refused for its content: change the words or the picture. Do not try to get around the rules.
