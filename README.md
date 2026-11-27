# Tachyon → Mihomo

Automatically converts **all categories** in the [Tachyon Lists catalog](https://github.com/Dushnilin/tachyon-lists) to Mihomo-compatible rule providers every six hours. New categories are discovered automatically.

## Use

Open the [generated branch](../../tree/generated) after the first successful [Actions run](../../actions). It contains a manifest and a providers.yaml with stable raw URLs. Copy only the providers you need into Nikki's mixin, then reference them in routing rules, for example:

```yaml
nikki-rules:
  - RULE-SET,youtube-domain,YOUTUBE
  - RULE-SET,telegram-domain,TELEGRAM
  - RULE-SET,telegram-ipcidr,TELEGRAM,no-resolve
  - MATCH,DIRECT
```

Do not load every provider on an embedded router. The generated catalog is a library, not a recommended runtime configuration.

## Conversion

Domain and domain_suffix entries become domain MRS; IPv4 and IPv6 CIDRs become IP MRS; keyword and regex entries become classical text providers. CI pins Mihomo v1.19.32 and checks its download hash. Unknown or unsupported source structures fail explicitly instead of silently dropping rules. The generated branch is replaced only after a successful build, avoiding endless history of generated binaries. No VPN credentials are needed.

## Attribution

Source data: [Dushnilin/tachyon-lists](https://github.com/Dushnilin/tachyon-lists) and its upstream sources. The original project has no explicit license in its GitHub metadata; obtain permission and respect upstream licenses before redistributing generated lists.
