"""Bounded volatile active-image conversations, exclusively accessed by the handler."""
import secrets
import time

class ChatError(ValueError):
    def __init__(self,status,code): self.status,self.code=status,code

class Sessions:
    def __init__(self,clock=time.monotonic,max_active=4,ttl=600):
        self.clock,self.max_active,self.ttl=clock,max_active,ttl
        self.data={}
    def expire(self):
        now=self.clock()
        for key in list(self.data):
            if self.data[key]['expires']<=now: del self.data[key]
    def start(self):
        self.expire()
        if len(self.data)>=self.max_active: raise ChatError(429,'session_limit')
        key=secrets.token_urlsafe(32)
        self.data[key]={'rev':0,'image':None,'pin':None,'turns':[],'expires':self.clock()+self.ttl}
        return {'session':key,'revision':0}
    def get(self,key,rev):
        self.expire()
        if not isinstance(key,str) or key not in self.data:raise ChatError(410,'session_expired_or_unknown')
        state=self.data[key]
        if type(rev) is not int or state['rev']!=rev:raise ChatError(409,'stale_revision')
        return state
    def apply(self,state,img,pin,turns):
        state.update(image=img,pin=pin,turns=turns,rev=state['rev']+1,expires=self.clock()+self.ttl)
        return state['rev']
    def reset(self,key,rev):
        state=self.get(key,rev)
        return {'revision':self.apply(state,None,None,[])}
