"""Make original PNG blocks for the example, with no bundled third-party art."""
from pathlib import Path
from PIL import Image
import sys


def make(root):
    root.mkdir()
    for name,dim,color in [("wide",(12,6),(221,5,37,255)),("tall",(6,12),(4,173,20,255)),
                            ("transparent",(4,4),(200,0,0,0))]:
        Image.new("RGBA",dim,color).save(root/(name+".png"))

if __name__=="__main__":
    make(Path(sys.argv[1]))
