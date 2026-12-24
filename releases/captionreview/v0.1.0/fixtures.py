# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import json
from pathlib import Path
def fixture(d):
 d=Path(d)
 policy={'extent_ms':7000,'min_duration_ms':1000,'max_duration_ms':4000,'max_chars_per_second':25,'max_chars_per_line':32}
 (d/'policy.json').write_text(json.dumps(policy))
 vtt='WEBVTT\n\n1\n00:00:00.000 --> 00:00:00.500\nWorkshop notes.\n\n2\n00:00:02.000 --> 00:00:03.500\nRead &lt;literal&gt; text.\n\n'
 (d/'source.vtt').write_text(vtt,encoding='utf-8')
 words={'words':[{'word':'Harbor','start_seconds':0,'end_seconds':0.5},{'word':'notes.','start_seconds':0.6,'end_seconds':1.6},{'word':'Read','start_seconds':3,'end_seconds':3.5},{'word':'later.','start_seconds':3.6,'end_seconds':4.6}]}
 (d/'words.json').write_text(json.dumps(words))
 return policy
