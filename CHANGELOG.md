# Changelog

## 1.3.1 (2026-12-13)

Printmich no longer holds on to memory after printing. It used to keep the footprint of its biggest print for good and grow a little with every print after that. Now it settles back to about 130 MB within seconds of a job finishing.

```
ghcr.io/au12/printmich:1.3.1
```

Measured with 45–50 MP originals, three rounds of 4×6, Letter and 13×19 prints, then a minute idle:

| | Before | After |
|---|---|---|
| Memory at idle afterwards | 589 MB, and climbing every round | 131 MB, flat |
| Highest point during a 13×19 | 842 MB | 343 MB |

Docker, which is where Unraid gets its figure, reported 80 MB for the container at idle after the same run.

### Fixed
- **Memory is handed back after each print.** The image now uses the jemalloc allocator, which returns freed memory to the system. The old allocator kept it, gave each render thread its own pool, and grew with every job.
- **No image cache.** libvips kept up to 100 MB of old pixel buffers that Printmich never reused.
- **Fewer render threads.** libvips started one thread per CPU core, 32 on a big server, each with its own buffers. It now uses at most 4, which renders one photo just as fast. Set `VIPS_CONCURRENCY` to change it.
- **Print jobs are encoded a band at a time** instead of through a memory map that kept the whole page resident until the last row was written.
- **Printer status checks reuse one TLS setup** instead of reloading the system's certificate bundle every few seconds while the UI is open.
- **Closing a print preview frees its image** in the browser.
- **The demo's virtual printer** decodes jobs at preview size instead of loading the whole page into memory.

### Added
- **Memory use is shown at the bottom of Settings**, so you can see what the container is using.

## 1.3.0 (2026-12-03)

Hidden prints can come back.

```
ghcr.io/au12/printmich:1.3.0
```

- **A Hidden view on the wall.** Once anything is hidden, a Hidden button with a count appears next to the year filter. It shows only the prints you've hidden, and the year filter still works there.
- **Show on wall.** Open a hidden print and choose Show on wall to put it back. The viewer moves on to the next hidden print, and returns you to the wall once none are left.
- **Undo right after hiding.** The message that confirms a print was hidden now has an Undo button.
- The prints API takes `hidden_only=true` to list just the hidden prints.

## 1.2.0 (2026-11-26)

A polished UI and a new logo.

```
ghcr.io/au12/printmich:1.2.0
```

- **New logo:** the PRO-310's ten ink tanks arched over a printer handing out a photo.
- **New look and motion:** navy and azure taken from the logo, with neutral gray wherever a print is judged. Ink tanks fill as pages load, a sheet feeds out of the slot when you print, and the logo's tanks hop while a job runs. All motion switches off if your device asks for reduced motion.
- **Paper names read as proper names everywhere,** for example "Semi-Gloss Photo Paper" and "Top Feed".
- Today keeps the photo on the table while it prints.

## 1.1.0 (2026-11-16)

Refilled and third-party ink.

```
ghcr.io/au12/printmich:1.1.0
```

- **Estimated ink levels** per tank, worked out from every print and calibrated by the refills you log.
- **Refill reminders** by level or by time, and scheduled prints wait instead of failing when a tank is nearly empty.
- **Prints stuck on a printer error are watched** for up to three days and finish once you clear it at the printer, with a notification telling you what to press.

## 1.0.0 (2026-11-16)

First release: scheduled photo prints from Immich to a Canon imagePROGRAF PRO-310 over IPP, with calibrated Canon papers, presets, and a photo wall.
