import io
import unittest
from unittest.mock import patch
from PIL import Image
from chat_state import Sessions,ChatError
import visionharbor as v

class ChatStateTests(unittest.TestCase):
    def test_bound_idle_expiry_and_forged_token(self):
        t=[0]
        s=Sessions(clock=lambda:t[0],max_active=2,ttl=20)
        for _ in range(2): s.start()
        with self.assertRaises(ChatError) as caught:s.start()
        self.assertEqual(caught.exception.status,429)
        t[0]=21
        with self.assertRaises(ChatError) as caught:s.get('not-a-capability',0)
        self.assertEqual(caught.exception.status,410)
        self.assertEqual(len(s.data),0)
        self.assertEqual(s.start()['revision'],0)
    def test_revision_reset_destroys_image_and_turns(self):
        s=Sessions();k=s.start()['session'];d=s.get(k,0)
        self.assertEqual(s.apply(d,b'bound','pin',[('q','a')]),1)
        with self.assertRaises(ChatError) as caught:s.reset(k,0)
        self.assertEqual(caught.exception.status,409)
        self.assertEqual(s.reset(k,1),{'revision':2})
        d=s.get(k,2)
        self.assertEqual((d['image'],d['pin'],d['turns']),(None,None,[]))
    def test_follow_restores_text_and_one_active_image_only(self):
        def blob(color):
            b=io.BytesIO();Image.new('RGB',(2,1),color).save(b,format='PNG');return b.getvalue()
        red,blue=blob('red'),blob('blue')
        response={'choices':[{'message':{'content':'Result'},'finish_reason':'stop'}]}
        with patch.object(v.backend,'request',return_value=response) as request:
            v.ask(1,'fixture',red,v.sha(red),'Which?', [('Name it Beacon','OK')])
            msgs=request.call_args.args[3]['messages']
            self.assertEqual([row['role'] for row in msgs],['user','assistant','user'])
            self.assertEqual(msgs[0]['content'][0]['text'],'Name it Beacon')
            self.assertEqual(msgs[1]['content'],'OK')
            self.assertEqual(msgs[2]['content'],'Which?')
            red_uri=msgs[0]['content'][1]['image_url']['url']
            v.ask(1,'fixture',blue,v.sha(blue),'What now?')
            msgs=request.call_args.args[3]['messages']
            self.assertEqual(len(msgs),1)
            self.assertNotEqual(red_uri,msgs[0]['content'][1]['image_url']['url'])
