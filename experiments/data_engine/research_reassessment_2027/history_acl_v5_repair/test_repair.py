import json
from pathlib import Path
import unittest
from controls import candidates
from verify_resets import verify
import hashlib
import tempfile
import numpy as np


class Checks(unittest.TestCase):
    def test_contact_loading(self):
        from screen import CONTACT, home_ready
        import xml.etree.ElementTree as ET
        root=ET.Element("hierarchy")
        ET.SubElement(root,"node",{"package":CONTACT,"content-desc":"Create contact"})
        self.assertFalse(home_ready(CONTACT,root))
        for label in ("Search contacts","No contacts yet","Highlights"):
            ET.SubElement(root,"node",{"package":CONTACT,"text":label})
        self.assertTrue(home_ready(CONTACT,root))

    def test_filter(self):
        xml=b'''<hierarchy rotation="0"><node bounds="[0,120][1080,2400]">
        <node enabled="true" clickable="true" bounds="[55,700][565,780]">
          <node text="Save" />
        </node>
        <node enabled="false" clickable="true" text="Off" bounds="[0,0][80,90]"/>
        <node enabled="true" clickable="true" text="Outside" bounds="[0,0][1081,90]"/>
        </node></hierarchy>'''
        self.assertEqual(candidates(xml,(1080,2400)),[dict(label="Save",resource="",bounds=[55,700,565,780])])
        for bad in [b'<!DOCTYPE x>'+xml,xml.replace(b'rotation="0"',b'rotation="1"'),
                    xml.replace(b'1080',b'1280'),xml.replace(b'true',b'false')]:
            with self.assertRaises(ValueError):
                candidates(bad,(1080,2400))

    def test_restore_fail_closed(self):
        with tempfile.TemporaryDirectory() as t:
            d=Path(t)
            name="ContactsAddContact"
            a=np.zeros((2400,1080,3),dtype=np.uint8)
            b=a.copy()
            b[0,0,0]=1
            for i,x in enumerate((a,b)):
                np.save(d/f"{name}{i}.npy",x)
            rows=[dict(stage="begin"),dict(stage="initial",reward=0)]
            for i,x in enumerate((a,b)):
                rows.append(dict(stage="check",attempt=i,screen=hashlib.sha256(x.tobytes()).hexdigest(),
                                 tree="T",db="D",focus=True))
            rows.extend([dict(stage="paired",ok=True,changed=0),dict(stage="summary",passed=3)])
            def write():
                events=[dict(r,task=name) for r in rows[:-1]]+[rows[-1]]
                (d/"events.jsonl").write_text("".join(json.dumps(r)+"\n" for r in events))
            write()
            with self.assertRaisesRegex(ValueError,"failed restoration"):
                verify(d)
            rows[3]["focus"]=False
            write()
            with self.assertRaisesRegex(ValueError,"bad capture"):
                verify(d)

    def test_verified_gate(self):
        rows=json.loads(Path(__file__).with_name("gemma_gate.json").read_bytes())
        self.assertEqual(sum(x["n"] for x in rows),2400)
        self.assertEqual([x["correct"] for x in rows if x["seed"]==502],[38,38,122,120])


if __name__=="__main__":
    unittest.main()
