import re
TIME=r"(?:(?P<{p}h>[0-9]{{2,6}}):)?(?P<{p}m>[0-5][0-9]):(?P<{p}s>[0-5][0-9])\.(?P<{p}ms>[0-9]{{3}})"
ARROW=re.compile(TIME.format(p="a")+r" --> "+TIME.format(p="b"))
def gettime(match,p):
    h,m,s,ms=(int(match[p+x] or 0) for x in ("h","m","s","ms"))
    return (3600*h+60*m+s)*1000+ms
