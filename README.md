# WhatsApp for Tekton

[![Tests](https://github.com/arabybot/tekton-whatsapp/actions/workflows/tests.yml/badge.svg)](https://github.com/arabybot/tekton-whatsapp/actions/workflows/tests.yml)

A Tekton task that tells your team on WhatsApp how a pipeline ended, from your own business number, through [ArabyBot](https://arabybot.com/?lang=en) and Meta's official WhatsApp Business API.

```bash
kubectl apply -f https://raw.githubusercontent.com/arabybot/tekton-whatsapp/v1.0.0/task/whatsapp-notify/1.0.0/whatsapp-notify.yaml
```

- [How to set it up and every parameter](task/whatsapp-notify/1.0.0/README.md)
- [A whole pipeline that uses it](task/whatsapp-notify/1.0.0/samples/notify-at-the-end.yaml)
- [The WhatsApp template, step by step](https://arabybot.com/integrations/github-actions?lang=en), in English, Arabic and French

## Developing

`python3 tests/test_script.py` runs the task's script against a stand-in for the API. `tests/e2e.sh` needs `kind` and `kubectl`: it starts a cluster, installs Tekton and runs whole pipelines. Both run on every change.

## License

MIT, see [LICENSE](LICENSE). Questions: support@arabybot.com
