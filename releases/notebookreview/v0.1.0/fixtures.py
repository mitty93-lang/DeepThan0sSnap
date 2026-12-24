# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import json
from pathlib import Path
def fixture(path,version):
 def md(i,s):return {'cell_type':'markdown','id':i,'metadata':{'hidden':'fictional-metadata'},'source':s}
 narrative=[md('overview','Harbor workshop <literal>'),md('steps',['Review first.\n','Then share.']),md('discard','Unselected narrative marker')]
 if version==2:narrative=[md('steps','Review again.'),md('overview','Harbor workshop <literal>'),md('new','Public next step'),md('discard','Unselected narrative marker')]
 obj={'nbformat':4,'nbformat_minor':5,'metadata':{'private':'fictional-top-marker'},'cells':narrative+[{'cell_type':'code','id':'code','metadata':{},'source':'# Fictional code marker, never executed','outputs':[{'output_type':'stream','name':'stdout','text':'fictional-output-marker'}],'execution_count':9}]}
 p=Path(path);p.write_text(json.dumps(obj),encoding='utf-8');return p
