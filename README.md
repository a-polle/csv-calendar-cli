# CSV Calendar CLI

Add events to a local CSV file and list them in chronological order. The command uses only the Python standard library. It runs offline and leaves the order of rows on disk unchanged.

## Try it

Use Python 3.10 or newer. These commands create a sample file in the current directory.

```sh
python3 calendar-cli.py --file sample.csv add --date 2028-02-29 --start 18:00 --end 19:30 --title "Choir practice" --notes "Hall A, upstairs"
python3 calendar-cli.py --file sample.csv list
```

Without `--file`, the calendar lives at `$XDG_DATA_HOME/csv-calendar/calendar.csv` or `$HOME/.local/share/csv-calendar/calendar.csv`. Listing an absent calendar leaves it absent. On POSIX, new calendars are created with owner-only permissions. Existing file permissions stay as they are.

## File format

Each UTF-8 row holds a date, start time, end time, title and optional notes. Include an empty final field when there are no notes. The writer handles commas and quotes. A line beginning with `#` is a comment.

```csv
# date,start_time,end_time,title,notes
2028-02-29,18:00,19:30,Choir practice,"Hall A, upstairs"
```

Use `YYYY-MM-DD` dates and 24-hour `HH:MM` times. Each entry must finish later on the same day. Use single-line titles and notes. Events have no time zone, recurrence or reminders. Write from one process at a time. Keep your CSV files outside shared folders if the entries are private.

## Tests

Run `python3 -B -m unittest -v`. Tests use temporary calendars and cover quoting, Unicode, date and time checks, sorting, file permissions and missing line endings.
