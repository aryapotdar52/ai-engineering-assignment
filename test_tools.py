import unittest

from tools import call_tool, parse_memory

SAMPLE = """Physical Memory Array
\tMaximum Capacity: 64 GB

Memory Device
\tSize: 16 GB

Memory Device
\tSize: No Module Installed
"""


class ToolTests(unittest.TestCase):
    def test_memory_parsing(self):
        r = parse_memory(SAMPLE)
        self.assertEqual((r["reported_maximum"], r["total_slots"], r["free_slots"]), ("64 GB", 2, 1))

    def test_no_data(self):
        self.assertIn("error", parse_memory(""))

    def test_allow_list(self):
        self.assertEqual(call_tool("rm -rf /")["error"], "unknown tool")


if __name__ == "__main__":
    unittest.main()
