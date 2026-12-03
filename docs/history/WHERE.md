# Where the 5 is

Every arm stops at these five. They already finish inside 4.5 minutes. Do not re-tune them.

| task | file | the whole fix |
|---|---|---|
| rich_3882 | `rich/prompt.py` | `self.console.print(error, markup=True)` |
| rich_2943 | `rich/style.py` | `style._hash = None` |
| rich_3006 | `rich/repr.py` | `if param.default is param.empty` |
| rich_3043 | `rich/_export_format.py` | move `<html>` above `<head>` |
| rich_2725 | `rich/table.py` | swap two border tuples |

The other five on the screen are the only ones that can move the score. Four of them are also one line. `rich_3052` is not. Skip it.

| task | file | line | gold |
|---|---|---|---|
| rich_3470 | `rich/console.py` | 2029 | `if self.record and not self._buffer_index` |
| requests_7205 | `src/requests/utils.py` | 231 | `if _netrc and any(_netrc)` |
| requests_6592 | `src/requests/status_codes.py` | 425 | add `"too_early"` to the existing tuple. Do not delete `unordered`. |
| requests_7433 | `src/requests/models.py` | 596 | `hasattr(data, "__iter__")` as well as `isinstance` |
| rich_3052 | `rich/prompt.py` | many | new `case_sensitive` argument through the class. 29 lines. Not this run. |

Local pytest scores `requests_6592` and `requests_7205` as zero even when the patch matches gold. Docker does not. A local zero on those two is not a failed edit.

## Run

Notebook: `current/final-gamma-4-G21.ipynb`
Panel: the cell after G21, already `MODE = "SCREEN"`

Stop unless the G21 cell prints `ARM: G21`, `budget is 4.5 minutes`, `skill compiles`.
Cell 87 prints an old arm name. Ignore it. Do not re-run any cell between G21 and the panel.

Paste the paste-block. Do not start another cell first.
