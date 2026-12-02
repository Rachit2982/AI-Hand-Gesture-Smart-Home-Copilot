import sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'backend'))
from gesture import Gate, angle
class TestGesture(unittest.TestCase):
 def test_angle(self): self.assertAlmostEqual(angle((0,0,0),(1,0,0),(2,0,0)),180)
 def test_gate(self):
  g=Gate(); self.assertIsNone(g.update('TWO_FINGERS',0)); self.assertEqual(g.update('TWO_FINGERS',1),('fan','on')); self.assertIsNone(g.update('TWO_FINGERS',2)); g.update('NONE',3); g.update('NONE',4); g.update('TWO_FINGERS',5); self.assertEqual(g.update('TWO_FINGERS',6),('fan','on'))
if __name__=='__main__': unittest.main()
