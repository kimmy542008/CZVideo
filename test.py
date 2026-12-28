Attempting to perform the InitializeDefaultDrives operation on the 'FileSystem' provider failed.
from engine import *
from threading import Event

with tempfile.TemporaryDirectory(dir=".") as d:
    x = probe(sys.argv[1])
    x.update(start=1, end=1.8, crop=(20, 10, 640, 360), logo=(22, 15, 70, 35))

    def run(items, m, e):
        export(items, m, e, d, Event(), lambda p: None)

    for e in formats:
        run([x], "批量转换", e)
        p = next(Path(d).glob("*." + e.lower()))
        y = probe(str(p))
        print(e, y["t"], y["a"])
        assert y["w"] == 640 and y["a"]
        read("ffmpeg", "-xerror", "-i", p, "-f", "null", "-")
    run([x, x], "音画分离", "MP4")
    z = probe(str(next(Path(d).glob("*无声.mp4"))))
    assert not z["a"] and len(list(Path(d).glob("*.wav"))) == 2
    run([x, z], "合并视频", "MPG")
    print(probe(str(next(Path(d).glob("*合并.mpg")))))
