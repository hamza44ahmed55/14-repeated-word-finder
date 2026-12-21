import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from wordrepeat import cli
from wordrepeat.cli import main


def run(argv):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = main(argv)
    return code, out.getvalue(), err.getvalue()


class CliTest(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)

    def write(self, name, text, encoding="utf-8"):
        path = Path(self.folder.name) / name
        path.write_text(text, encoding=encoding)
        return str(path)

    def test_counts_a_file(self):
        path = self.write("a.txt", "the walk goes on\nthe walk ends\n")
        code, out, err = run([path, "--min-count", "2"])
        self.assertEqual(code, 0)
        self.assertEqual(err, "")
        self.assertIn("walk", out)

    def test_empty_file_is_not_an_error(self):
        path = self.write("empty.txt", "")
        code, out, _ = run([path])
        self.assertEqual(code, 0)
        self.assertIn("no word reaches the threshold", out)

    def test_missing_file_fails_with_a_message(self):
        code, out, err = run([str(Path(self.folder.name) / "nope.txt")])
        self.assertEqual(code, 1)
        self.assertIn("nope.txt", err)
        self.assertEqual(out, "")

    def test_a_folder_is_named_as_the_problem(self):
        code, _, err = run([self.folder.name])
        self.assertEqual(code, 1)
        self.assertIn("is a folder, not a file", err)

    def test_invalid_utf8_fails_without_a_traceback(self):
        path = Path(self.folder.name) / "bad.txt"
        path.write_bytes(b"good text\n\xff\xfe broken\n")
        code, _, err = run([str(path)])
        self.assertEqual(code, 1)
        self.assertIn("not valid utf-8", err.lower())
        self.assertNotIn("Traceback", err)

    def test_another_encoding_can_be_named(self):
        path = Path(self.folder.name) / "latin.txt"
        path.write_bytes("café café".encode("latin-1"))
        code, out, _ = run([str(path), "--encoding", "latin-1"])
        self.assertEqual(code, 0)
        self.assertIn("café", out)

    def test_json_shape(self):
        path = self.write("a.txt", "walk walk run run run")
        code, out, _ = run([path, "--json"])
        self.assertEqual(code, 0)
        payload = json.loads(out)
        self.assertEqual(payload["source"], path)
        self.assertEqual(payload["repeats"][0]["word"], "run")
        self.assertEqual(payload["repeats"][0]["count"], 3)
        self.assertIn("per_thousand", payload["repeats"][0])

    def test_json_keeps_arabic_readable(self):
        path = self.write("ar.txt", "كتاب كتاب")
        code, out, _ = run([path, "--json"])
        self.assertEqual(code, 0)
        self.assertIn("كتاب", out)
        self.assertNotIn("\\u", out)

    def test_keep_stopwords_counts_them(self):
        path = self.write("a.txt", "the the")
        code, out, _ = run([path, "--keep-stopwords"])
        self.assertEqual(code, 0)
        self.assertIn("the", out)

    def test_extra_stopwords_come_from_a_file(self):
        words = self.write("ignore.txt", "walk\n")
        path = self.write("a.txt", "walk walk run run")
        code, out, _ = run([path, "--ignore", words])
        self.assertEqual(code, 0)
        self.assertNotIn("walk", out)
        self.assertIn("run", out)

    def test_missing_stopword_file_fails(self):
        path = self.write("a.txt", "walk walk")
        code, _, err = run([path, "--ignore", str(Path(self.folder.name) / "gone.txt")])
        self.assertEqual(code, 1)
        self.assertIn("gone.txt", err)

    def test_min_count_below_two_is_refused(self):
        path = self.write("a.txt", "walk walk")
        with self.assertRaises(SystemExit) as caught:
            run([path, "--min-count", "1"])
        self.assertEqual(caught.exception.code, 2)

    def test_phrases_are_reported(self):
        path = self.write("a.txt", "the same words here\nthe same words there\n")
        code, out, _ = run([path, "--phrases", "3", "--min-count", "2"])
        self.assertEqual(code, 0)
        self.assertIn("the same words", out)

    def test_two_files_are_reported_separately(self):
        one = self.write("one.txt", "walk walk")
        two = self.write("two.txt", "run run")
        code, out, _ = run([one, two, "--json"])
        self.assertEqual(code, 0)
        payload = json.loads(out)
        self.assertEqual(len(payload), 2)
        self.assertEqual([p["repeats"][0]["word"] for p in payload], ["walk", "run"])

    def test_one_bad_file_does_not_hide_the_good_one(self):
        good = self.write("good.txt", "walk walk")
        code, out, err = run([good, str(Path(self.folder.name) / "gone.txt")])
        self.assertEqual(code, 1)
        self.assertIn("walk", out)
        self.assertIn("gone.txt", err)


class ThresholdAndOptionTest(unittest.TestCase):
    def test_a_word_used_twice_is_not_reported_at_a_threshold_of_three(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "a.txt"
            path.write_text("walk walk run run", encoding="utf-8")
            code, out, _ = run([str(path), "--min-count", "3"])
            self.assertEqual(code, 0)
            self.assertIn("no word reaches the threshold", out)

    def test_min_length_zero_is_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "a.txt"
            path.write_text("walk walk", encoding="utf-8")
            with self.assertRaises(SystemExit) as caught:
                run([str(path), "--min-length", "0"])
            self.assertEqual(caught.exception.code, 2)

    def test_keep_stopwords_still_honours_the_ignore_file(self):
        with tempfile.TemporaryDirectory() as folder:
            words = Path(folder) / "ignore.txt"
            words.write_text("walk\n", encoding="utf-8")
            path = Path(folder) / "a.txt"
            path.write_text("walk walk run run", encoding="utf-8")
            code, out, _ = run([str(path), "--keep-stopwords", "--ignore", str(words)])
            self.assertEqual(code, 0)
            self.assertNotIn("walk", out)
            self.assertIn("run", out)

    def test_both_skip_counts_are_reported_even_with_no_stopwords(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "a.txt"
            path.write_text("walk walk", encoding="utf-8")
            code, out, _ = run([str(path), "--min-length", "5"])
            self.assertEqual(code, 0)
            self.assertIn("0 skipped as stopwords", out)
            self.assertIn("2 too short", out)


class EncodingOptionTest(unittest.TestCase):
    def test_a_bytes_to_bytes_codec_is_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "a.txt"
            path.write_text("walk walk", encoding="utf-8")
            with self.assertRaises(SystemExit) as caught:
                run([str(path), "--encoding", "hex"])
            self.assertEqual(caught.exception.code, 2)

    def test_an_unknown_encoding_is_refused_without_a_traceback(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "a.txt"
            path.write_text("walk walk", encoding="utf-8")
            with self.assertRaises(SystemExit) as caught:
                run([str(path), "--encoding", "nonsense"])
            self.assertEqual(caught.exception.code, 2)

    def test_an_unknown_encoding_writes_no_traceback(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "a.txt"
            path.write_text("walk walk", encoding="utf-8")
            err = io.StringIO()
            with redirect_stderr(err), redirect_stdout(io.StringIO()):
                with self.assertRaises(SystemExit):
                    main([str(path), "--encoding", "nonsense"])
            self.assertIn("unknown encoding", err.getvalue())
            self.assertNotIn("Traceback", err.getvalue())


class ChunkBoundaryTest(unittest.TestCase):
    def test_a_word_split_across_chunks_is_one_word(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "long.txt"
            # A word longer than the read size, so it must be stitched together.
            path.write_text("walk " + "x" * 40 + " walk", encoding="utf-8")
            original = cli.CHUNK
            cli.CHUNK = 7
            try:
                lines = list(cli.read_lines(path, "utf-8"))
            finally:
                cli.CHUNK = original
            self.assertEqual(" ".join(lines), "walk " + "x" * 40 + " walk")

    def test_a_multibyte_character_split_across_chunks_survives(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "ar.txt"
            path.write_text("كتاب كتاب", encoding="utf-8")
            original = cli.CHUNK
            cli.CHUNK = 3   # shorter than one Arabic letter in bytes
            try:
                lines = list(cli.read_lines(path, "utf-8"))
            finally:
                cli.CHUNK = original
            self.assertEqual(lines, ["كتاب كتاب"])

    def test_a_long_line_is_cut_at_a_space_so_no_word_is_split(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "one-line.txt"
            words = [f"w{i}" for i in range(500)]
            path.write_text(" ".join(words), encoding="utf-8")
            original_chunk, original_line = cli.CHUNK, cli.MAX_LINE
            cli.CHUNK, cli.MAX_LINE = 64, 200
            try:
                lines = list(cli.read_lines(path, "utf-8"))
            finally:
                cli.CHUNK, cli.MAX_LINE = original_chunk, original_line
            got = " ".join(lines).split()
            self.assertEqual(got, words)
            self.assertGreater(len(lines), 1)

    def test_a_file_with_no_line_break_does_not_grow_without_limit(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "one-line.txt"
            text = " ".join(["word"] * 4000)
            path.write_text(text, encoding="utf-8")
            original_chunk, original_line = cli.CHUNK, cli.MAX_LINE
            cli.CHUNK, cli.MAX_LINE = 128, 512
            try:
                lines = list(cli.read_lines(path, "utf-8"))
                self.assertGreater(len(lines), 1)
                self.assertTrue(all(len(line) <= 128 + 512 for line in lines))
                self.assertEqual("".join(lines).replace(" ", ""), text.replace(" ", ""))
            finally:
                cli.CHUNK, cli.MAX_LINE = original_chunk, original_line

    def test_a_file_ending_mid_character_is_reported(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "cut.txt"
            path.write_bytes("كتاب".encode("utf-8")[:5])
            with self.assertRaises(cli.ReadError):
                list(cli.read_lines(path, "utf-8"))


if __name__ == "__main__":
    unittest.main()
