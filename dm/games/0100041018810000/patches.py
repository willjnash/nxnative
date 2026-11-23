# WRC Generations: changes to its own modules, checked by NSO build ID.
# Nintendo SDK module changes belong to dm/tools/sdk_patches.py.
CUTS = {
    # 1.2.2 (v262144). At start the engine reserves four arenas of 1 GB each (main+0x10d0b68: four
    # calls to the arena reserve at main+0xf8159c, which stores the size at arena +0xc and calls
    # nn::os::AllocateAddressRegion), then commits them 2 MB at a time with AllocateMemoryPages
    # (main+0xf815a8, which does not check the stored size). With the 3.1 GB heap the game sets
    # (SetHeapSize 0xc6400000 of the 3.2 GB pool) that is 7.4 GB of address space, more than an
    # iPhone reserves. At boot the four arenas map 6, 6, 4 and 2 MB. On a Switch the heap is
    # backed by memory when it is set, so the arenas together can map only what the pool leaves,
    # about 0.1 GB. 256 MB each keeps more than twice that per arena, and the four fit the
    # iPhone layout's alias region. An address-space adaptation; open: the arenas' peak in play.
    'b8be1cfae53caebe35c12bfc48aff505': [
        (0x10d0cd8, '0100a852', '0100a252', 'arena 0 reserve: 1 GB to 256 MB'),
        (0x10d0ce4, '0100a852', '0100a252', 'arena 1 reserve: 1 GB to 256 MB'),
        (0x10d0cf0, '0100a852', '0100a252', 'arena 2 reserve: 1 GB to 256 MB'),
        (0x10d0cfc, '0100a852', '0100a252', 'arena 3 reserve: 1 GB to 256 MB'),
        # The task scheduler's (enkiTS) sleep and wake race on Apple cores, and the game froze for good (the KT Racing logo, 1 run in 3; DM_WATCH_STALL dump: the main
        # thread spinning in the scheduler's task loop, main+0xfcda04, every worker in AcquireSemaphore with the semaphore's count 0 and no wake ever sent). A worker with
        # nothing to do adds itself to the waiting count (the scheduler's +0x50: ldaxr / add / stlxr at main+0xfcd730), then reads the task pipes with plain loads (main+0xfcd740) and
        # sleeps when they are empty; the code that completes a task takes its counter down the same way (main+0xfcdf80) and wakes as many workers as the waiting count it then
        # reads with a plain load (main+0xfcdf90). A store-release does not order a later plain load, so both sides can read the old value: the worker sees no task and sleeps,
        # the waker sees no sleeper and wakes none (store buffering, which Armv8 allows; the Switch's Cortex-A57 apparently did not show it). Each loop becomes one atomic add
        # with acquire and release (ldaddal, Armv8.1, on every Apple core) followed by dmb ish, so the update is visible before the load that decides
        (0xfcd730, 'a8fe5f88', '29008052', 'scheduler sleep: mov w9, #1 (was ldaxr w8, [x21])'),
        (0xfcd734, '08050011', 'a802e9b8', 'scheduler sleep: ldaddal w9, w8, [x21] (waiting count + 1)'),
        (0xfcd738, 'a8fe0988', 'bf3b03d5', 'scheduler sleep: dmb ish before the pipe loads'),
        (0xfcd73c, 'a9ffff35', '1f2003d5', 'scheduler sleep: nop (was the retry cbnz)'),
        # The waker publishes the task in a pipe (its write index, after dmb ish, main+0xfcdf34), adds to the task set's count (ldaxr / stlxr, main+0xfcdf4c) and then, on the path
        # every added task takes (b.ne at main+0xfcdf64), reads the waiting count at main+0xfcdf90 with nothing ordering it after the stores: the cut there below covered only the
        # path of a task set that completes at once, and the logo still froze (1 run in 4). This loop runs on every path
        (0xfcdf4c, 'c9fe5f88', 'c902e8b8', 'scheduler add: ldaddal w8, w9, [x22] (task set count + added; w9 = the old count, as the loop left it)'),
        (0xfcdf50, '2a01080b', 'bf3b03d5', 'scheduler add: dmb ish before the waiting-count load'),
        (0xfcdf54, 'cafe0b88', '1f2003d5', 'scheduler add: nop (was stlxr)'),
        (0xfcdf58, 'abffff35', '1f2003d5', 'scheduler add: nop (was the retry cbnz)'),
        (0xfcdf80, '88fe5f88', '09008012', 'scheduler wake: mov w9, #-1 (was ldaxr w8, [x20])'),
        (0xfcdf84, '08050051', '8802e9b8', 'scheduler wake: ldaddal w9, w8, [x20] (task counter - 1)'),
        (0xfcdf88, '88fe0988', 'bf3b03d5', 'scheduler wake: dmb ish before the waiting-count load'),
        (0xfcdf8c, 'a9ffff35', '1f2003d5', 'scheduler wake: nop (was the retry cbnz)'),
    ],
}

# How general each patch is and could be (dm/tools/docs_patches.py "Binding", listed in docs/agents/game-patches.md)
BINDING = [
    {'what': 'four 1 GB engine arenas to 256 MB each', 'now': 'build', 'goal': 'game', 'purpose': 'address space',
     'why': "Kylotonn's own arena layout in main; the cause, an iPhone's address space, is a platform limit"},
    {'what': 'enkiTS sleep / wake: atomic update + dmb ish before the load that decides', 'now': 'build', 'goal': 'engine', 'purpose': 'race',
     'why': "a store-buffering race in the game's task scheduler; an engine rule would match enkiTS's WaitForNewTasks / wake shapes in any module, not done yet (open)"},
]
