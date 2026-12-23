# WhatsApp notification for Tekton

Tells your team on WhatsApp how a pipeline ended. The message comes from your own business number through [ArabyBot](https://arabybot.com/?lang=en) and Meta's official WhatsApp Business API, so there is no phone to keep connected.

What arrives:

> [FAILED] shop
>
> main 4f1c2aa, run shop-x7k2p https://tekton.example.com/#/namespaces/ci/pipelineruns/shop-x7k2p

## Install the task

```bash
kubectl apply -f https://raw.githubusercontent.com/arabybot/tekton-whatsapp/v1.0.0/task/whatsapp-notify/1.0.0/whatsapp-notify.yaml
```

## Set up

1. **Your number.** [Create an ArabyBot account](https://arabybot.com/?lang=en) and connect your WhatsApp Business number. Under *Developer tools* create a send key, which starts with `abk_`. ArabyBot is a paid service, and Meta charges template messages by the recipient's country.
2. **The key.** Keep it in a Secret, under the name `key`:

   ```bash
   kubectl create secret generic arabybot --from-literal=key=abk_your_key
   ```

3. **The template.** WhatsApp delivers a business message at any hour only when it uses a template Meta approved. Create one in the *utility* category with two variables:

   > Build result: {{1}}
   > Details: {{2}}
   > Sent by your build system.

The guide to [WhatsApp notifications from a build pipeline](https://arabybot.com/integrations/github-actions?lang=en) shows the same template step by step, in English, Arabic and French.

## Use it

Put the task in the pipeline's `finally` section, so it runs whether the other tasks passed or failed:

```yaml
  finally:
    - name: whatsapp
      taskRef:
        name: whatsapp-notify
      params:
        - name: to
          value: ["201001234567", "966501234567"]
        - name: status
          value: $(tasks.status)
        - name: pipeline
          value: $(context.pipeline.name)
        - name: details
          value: "$(params.revision), run $(context.pipelineRun.name)"
        - name: template
          value: build_result
```

A whole pipeline is in [samples](https://github.com/arabybot/tekton-whatsapp/tree/main/task/whatsapp-notify/1.0.0/samples).

## Parameters

| Name | What it is | Default |
|---|---|---|
| `to` | The phones to write to, with their country codes | required |
| `pipeline` | What the message is about, such as the project's name | required |
| `status` | How the pipeline ended: `$(tasks.status)` in a `finally` section | none |
| `only-failures` | With `"true"`, a pipeline that passed sends nothing | `"false"` |
| `details` | One line about this run, such as the branch and the commit | none |
| `link` | The address of the run in your dashboard | none |
| `template` | The name of an approved template with two variables | a plain text, see below |
| `language` | The template's language | `en` |
| `from` | The number to send from, when your account has more than one | your only number |
| `secret` | The Secret that holds the send key, under the name `key` | `arabybot` |
| `api` | The address of the send API | `https://app.arabybot.com/api/v1` |

Without a `template` a plain text goes out, which WhatsApp delivers only within 24 hours of that person's last message to your number.

## Good to know

- **A message that was not sent fails the task**, and the reason is in its log. In a `finally` section that marks the pipeline as failed too: put `onError: continue` beside its `taskRef` to keep the build's own result.
- **No message twice.** A send that fails for a moment is tried again, and ArabyBot recognises the same message.
- **The log is safe to share.** Phones are shortened in it and the key is never written.
- The step runs without root and without any extra right, on amd64, arm64, s390x and ppc64le.

The same messages are available for [GitHub Actions, GitLab CI, Woodpecker and Drone](https://github.com/arabybot/ci-whatsapp) and for [Buildkite](https://github.com/arabybot/whatsapp-notify-buildkite-plugin), and for alerts from [Prometheus](https://arabybot.com/integrations/prometheus?lang=en), [Zabbix](https://arabybot.com/integrations/zabbix?lang=en) and [Checkmk](https://arabybot.com/integrations/checkmk?lang=en).

MIT license. Questions: support@arabybot.com
