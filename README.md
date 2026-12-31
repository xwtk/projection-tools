# Projection add-ons: build and test tools

Sources and tools behind `packages/projection.ev-routing` and `packages/projection.carplay-ultra`. They stack on
`projection.carplay-aa` and edit none of the methods the projection packages edit (`addoncheck.py`).

| Path | Does |
|------|------|
| `livepatch/` | `bin/livepatch` of both packages (below). |
| `build.py` | Each package's smali and fingerprint packs, from its Java. It needs the stock reference smali, the porter's classes and the Android SDK, which are not in this repository. |
| `srccheck.py` | Checks that the classes in each package's `files/porter` are its Java (no stock smali needed). |
| `native.py` | Builds `ultra.bin` and `libcarplayev.so` from source and checks them against what the packages ship. |
| `stubs/` | Compile-only signatures of the head unit's classes the add-ons call. Never packaged. |
| `addoncheck.py` | Fails when two packages edit the same method or add the same class to an app. |
| `gatetest.py` | The caves in a Thumb-2 emulator (Unicorn). |
| `movetest.py` | `livepatch` on a copy of a library with its code moved; `gatetest.py` then checks the result. |

## livepatch

`livepatch_addons.c` is projection.carplay-aa's `livepatch.c` with the kinds `ultra` (libCarPlayCore), `session` (libiap2session)
and `client` (libiap2client), patched as its `recv` kind is: each site by a byte window that matches once (and its exported
function where it has one), the stock instructions checked, the code in a cave in a new LOAD, its table filled on the unit.
`session` also adds two zeroed words to the library's writable LOAD (the slots libcarplayev.so sets), makes entry 33 of
`iAP2CtlHandleMsgFuncList` (a dead second 0x5202) the 0x4300 entry, whose handler is in the cave, has
`iAP2ControlIden_InitBeforeCreatePacket` enable the vehicle status group (0x13) through the cave, and puts the control
session's mutex and the session handle's offsets, read from the stock code, in the cave's header. There is no version
check: what libcarplayev.so relies on is checked in the library, and a library without it is refused (`session` and
`client`). `ultra` knows both builds of libCarPlayCore, the older one (to USA 260507) and the newer one (Brazil 260415, Korea 260902, USA
260903), which keeps the request of POST /command in other places: the newer one's gate goes to `command_r8` in `ultra.S`. `movetest.py` also re-encodes the code's calls into the PLT, so the session kind is tested on moved copies.

A fourth kind, `aa` (libautoreceiver_infobank, for Android Auto), adds no cave: three places in stock functions are changed. It
gives the same file before or after projection.turn-by-turn's `recv`. `build.py aa` builds HKMC_GPM's part of
projection.ev-routing; `aatest/` tests its message and the preconditioning watcher (javac with the package's `native/{aa,ev,mod}`, `stubs/`,
`aatest/` and a JSON jar plus the SDK's `android.jar`, then `java epp.ev.AaModelTest` and `java epp.ev.AaWatchTest`; `aatest/epp/Nav.java` and
`aatest/android/os/SystemClock.java` stand in for turn-by-turn's `epp.Nav` and the head unit's clock, test only). The same watcher in
HKMC_GPM reads `epp.Nav` (projection.turn-by-turn) and calls `Precondition`: Android Auto's battery warming for a DC fast charger.
`build.py aa` is `epp.ev.Aa` with `Precondition` in HKMC_GPM; it needs `UNIVERSAL/ref/stock/HKMC_GPM_smali` and an apk at
`UNIVERSAL/tgt/ev6_usa/system/app/HKMC_GPM.apk` (only its resource ids are read; an empty one is fine).

`evtest/` tests projection.ev-routing's `Precondition` against a fake car (javac with `native/ev/Precondition.java` and `Mod.java` and the
SDK's `android.jar`, then `java epp.ev.PreconditionTest`). The session cave also takes the RouteGuidanceUpdate parameters 22-26 (slot 2) and makes
a 6-entry copy of the StartRouteGuidanceUpdate parameter table at run time; `gatetest.py` runs the stock parser and serializer for both.
`native.py ev` is built with NDK r27d (`-z max-page-size=4096`) and accepts new exports.

| File | Purpose |
|------|---------|
| `ultra.S`, `client.S`, `session.S`, `common.S`, `gate.c` | The caves. |
| `ultra.bin` | CarPlay Ultra's compiled native code (cp-climate 1.2.2), from `ultra/`. |
| `ultra/` | Its source: `seg.S` (entry stubs, table), `hooks.c`, `cpc.h`, `livi_hid.h` and `vspi.bplist` (generated from LIVI, commit in `LIVI-COMMIT`). GPL-3.0-or-later, based on LIVI by Lasse Heitgres (https://github.com/f-io/LIVI). |
| `gen_caves.py`, `caves_gen.h` | Links the caves and writes the generated header. |

The `ultra.bin` here is cp-climate 1.2.2's build of `ultra/` with its log lines reworded in place, so `native.py ultra`
gives the same code with the strings laid out differently. To ship a new build: `native.py ultra livepatch/ultra.bin`,
then `gen_caves.py` and `livepatch` below, then `gatetest.py` and `movetest.py`.

It is the same source for both packages, and not projection.carplay-aa's own binary, because the caves are GPL-3.0-or-later.
NDK r21e, `A=packages/projection.carplay-aa/native/livepatch` (projection.carplay-ultra 1.0.2: NDK r27c, `armv7a-linux-androideabi21-clang`
with `-Wl,-z,max-page-size=4096`; projection.ev-routing's has no `ultra` change and stays as it is):

```sh
python3 gen_caves.py caves_gen.h          # "caves_gen.h ultra" links only that cave anew; CAVES_CC and CAVES_BINUTILS: an NDK instead of GCC
armv7a-linux-androideabi19-clang -O2 -fPIE -pie -Wall -Wextra -I$A -o livepatch livepatch_addons.c $A/navtest.c -ldl
python3 $A/strip_gnu_dynamic.py livepatch
```

## Where this came from

Moved out of [hmg_nemesis](https://github.com/xwtk/hmg_nemesis) (`NEMESIS Source/tools/addons`) at commit `41ae0bc`, with its history. Paths above
such as `packages/projection.ev-routing` are now the [projection.ev-routing](https://github.com/xwtk/projection.ev-routing)
and [projection.carplay-ultra](https://github.com/xwtk/projection.carplay-ultra) repositories; `packages/projection.carplay-aa/native/livepatch`
is in [projection.carplay-aa](https://github.com/xwtk/projection.carplay-aa); the porter is in hmg_nemesis.

License: AGPL-3.0 (`LICENSE`), except the parts whose own notices say otherwise (`livepatch/ultra/NOTICE`).
