// Read hardware counters for one program on Windows through ETW.
// Needs administrator rights. Installs nothing and loads no driver.
//
//   pmc count  SRC[,SRC...] -- prog args        totals per thread
//   pmc sample SRC INTERVAL OUT -- prog args    instruction address every INTERVAL events
//
// Example for MinGW-w64 g++ with compatible Windows ETW headers and libraries:
// g++ -O2 -municode -static pmc.cpp -o pmc.exe -ladvapi32
// Source names are the ones `wpr -pmcsources` lists. Check each against a known
// answer before using it: see references/windows-machine.md.
#define _WIN32_WINNT 0x0A00
#include <windows.h>
#include <evntcons.h>
#include <evntrace.h>

#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <map>
#include <string>
#include <utility>
#include <vector>

using std::map;
using std::pair;
using std::vector;
using std::wstring;

static const GUID kThread = {0x3d6fa8d1, 0xfe05, 0x11d0, {0x9d, 0xda, 0x00, 0xc0, 0x4f, 0xd7, 0xba, 0x7c}};
static const GUID kPerf = {0xce1dbfb4, 0x137e, 0x4da6, {0x87, 0xb0, 0x3f, 0x59, 0xaa, 0x10, 0x2c, 0xbc}};
static const GUID kImage = {0x2cb15d1d, 0x5fc1, 0x11d2, {0xab, 0xe1, 0x00, 0xa0, 0xc9, 0x11, 0xf5, 0x18}};

// TRACE_INFO_CLASS values; not every SDK header names them.
static const auto kSampleInterval = (TRACE_INFO_CLASS)5;
static const auto kSampleSource = (TRACE_INFO_CLASS)6;
static const auto kSourceList = (TRACE_INFO_CLASS)7;
static const auto kCounterEvents = (TRACE_INFO_CLASS)8;
static const auto kCounterSources = (TRACE_INFO_CLASS)9;

static const UCHAR kContextSwitch = 36, kTimerSample = 46, kCounterSample = 47;
static const ULONG kCounterProfileGroup = 0x400;  // second group mask: counter-driven samples

struct OnCpu {                // what one processor is running
    vector<ULONG64> start;    // counter values when the thread was switched in
    DWORD tid = 0;
    LONGLONG time = 0;
    bool valid = false;
};
struct Image {
    ULONG64 base, size;
    wstring path;
};

static bool g_sample;
static DWORD g_pid;
static double g_ticksPerSecond;
static vector<wstring> g_names;
static vector<ULONG> g_ids;
static map<USHORT, OnCpu> g_cpu;
static map<DWORD, vector<double>> g_total;
static map<DWORD, double> g_seconds;
static map<DWORD, DWORD> g_tidToPid;
static map<DWORD, unsigned> g_samplesPerThread;
static vector<pair<DWORD, ULONG64>> g_samples;
static vector<Image> g_images;

static void onContextSwitch(PEVENT_RECORD e) {
    BYTE* data = (BYTE*)e->UserData;
    DWORD newTid = *(DWORD*)data, oldTid = *(DWORD*)(data + 4);
    ULONG64* value = nullptr;
    size_t n = 0;
    for (int i = 0; i < e->ExtendedDataCount; i++) {
        if (e->ExtendedData[i].ExtType == EVENT_HEADER_EXT_TYPE_PMC_COUNTERS) {
            value = (ULONG64*)e->ExtendedData[i].DataPtr;
            n = e->ExtendedData[i].DataSize / sizeof(ULONG64);
        }
    }
    OnCpu& cpu = g_cpu[e->BufferContext.ProcessorNumber];
    LONGLONG now = e->EventHeader.TimeStamp.QuadPart;
    if (value && cpu.valid && cpu.tid == oldTid) {
        vector<double>& total = g_total[oldTid];
        total.resize(n);
        for (size_t i = 0; i < n; i++) total[i] += double(value[i] - cpu.start[i]);
        g_seconds[oldTid] += (now - cpu.time) / g_ticksPerSecond;
    }
    cpu.valid = value != nullptr;
    cpu.tid = newTid;
    cpu.time = now;
    if (value) cpu.start.assign(value, value + n);
}

static void WINAPI onEvent(PEVENT_RECORD e) {
    const GUID& provider = e->EventHeader.ProviderId;
    UCHAR op = e->EventHeader.EventDescriptor.Opcode;
    BYTE* data = (BYTE*)e->UserData;
    if (IsEqualGUID(provider, kThread)) {
        if (op == 1 || op == 3) g_tidToPid[*(DWORD*)(data + 4)] = *(DWORD*)data;
        else if (op == kContextSwitch) onContextSwitch(e);
    } else if (IsEqualGUID(provider, kPerf)) {
        if (!g_sample || op != (g_ids[0] ? kCounterSample : kTimerSample)) return;
        DWORD tid = *(DWORD*)(data + 8);
        g_samplesPerThread[tid]++;
        g_samples.push_back({tid, *(ULONG64*)data});
    } else if (IsEqualGUID(provider, kImage)) {
        if ((op == 10 || op == 3) && *(DWORD*)(data + 16) == g_pid)
            g_images.push_back({*(ULONG64*)data, *(ULONG64*)(data + 8), (wchar_t*)(data + 56)});
    }
}

static bool resolveSources(const wstring& list) {
    static BYTE buffer[1 << 18];
    ULONG size = 0;
    if (TraceQueryInformation(0, kSourceList, buffer, sizeof buffer, &size)) return false;
    map<wstring, ULONG> known;
    for (BYTE* p = buffer;;) {
        auto* s = (PROFILE_SOURCE_INFO*)p;
        known[s->Description] = s->Source;
        if (!s->NextEntryOffset) break;
        p += s->NextEntryOffset;
    }
    for (size_t i = 0; i <= list.size();) {
        size_t j = std::min(list.find(L',', i), list.size());
        wstring name = list.substr(i, j - i);
        if (!known.count(name)) {
            fprintf(stderr, "unknown source %ls; available:", name.c_str());
            for (auto& k : known) fprintf(stderr, " %ls", k.first.c_str());
            fprintf(stderr, "\n");
            return false;
        }
        g_names.push_back(name);
        g_ids.push_back(known[name]);
        i = j + 1;
    }
    return true;
}

static void enableProfilePrivilege() {
    HANDLE token;
    if (!OpenProcessToken(GetCurrentProcess(), TOKEN_ADJUST_PRIVILEGES | TOKEN_QUERY, &token)) return;
    TOKEN_PRIVILEGES p{};
    p.PrivilegeCount = 1;
    LookupPrivilegeValueW(0, L"SeSystemProfilePrivilege", &p.Privileges[0].Luid);
    p.Privileges[0].Attributes = SE_PRIVILEGE_ENABLED;
    AdjustTokenPrivileges(token, 0, &p, 0, 0, 0);
    CloseHandle(token);
}

static void check(const char* step, ULONG rc) {
    if (rc) printf("%s failed: error %lu\n", step, rc);
}

static void printCounts(DWORD mainTid) {
    vector<pair<double, DWORD>> order;
    for (auto& s : g_seconds)
        if (g_tidToPid[s.first] == g_pid) order.push_back({s.second, s.first});
    std::sort(order.rbegin(), order.rend());
    printf("%10s %9s", "thread", "seconds");
    for (auto& n : g_names) printf(" %24ls", n.c_str());
    puts("");
    for (size_t i = 0; i < order.size() && i < 4; i++) {
        DWORD tid = order[i].second;
        printf("%9lu%c %9.3f", tid, tid == mainTid ? '*' : ' ', order[i].first);
        for (double v : g_total[tid]) printf(" %24.0f", v);
        puts("");
    }
}

// One line per sample of the busiest thread: thread, offset in the module, module.
static void writeSamples(const wchar_t* path) {
    DWORD busiest = 0;
    unsigned most = 0;
    for (auto& s : g_samplesPerThread)
        if (g_tidToPid[s.first] == g_pid && s.second > most) most = s.second, busiest = s.first;
    FILE* out = _wfopen(path, L"w");
    if (!out) {
        printf("cannot write %ls\n", path);
        return;
    }
    printf("thread %lu samples %u\n", busiest, most);
    for (auto& s : g_samples) {
        if (s.first != busiest) continue;
        const Image* in = nullptr;
        for (auto& m : g_images)
            if (s.second >= m.base && s.second < m.base + m.size) in = &m;
        wstring name = in ? in->path.substr(in->path.rfind(L'\\') + 1) : L"?";
        fprintf(out, "%lu %llx %ls\n", s.first, in ? s.second - in->base : s.second, name.c_str());
    }
    fclose(out);
}

int wmain(int argc, wchar_t** argv) {
    int split = 1;
    while (split < argc && wstring(argv[split]) != L"--") split++;
    g_sample = argc > 1 && wstring(argv[1]) == L"sample";
    if (split + 1 >= argc || split != (g_sample ? 5 : 3)) {
        puts("usage: pmc count SRC[,SRC...] -- prog args\n"
             "       pmc sample SRC INTERVAL OUT -- prog args");
        return 1;
    }
    if (!resolveSources(argv[2])) return 1;
    enableProfilePrivilege();

    wchar_t session[] = L"pmc-session", file[MAX_PATH];
    GetTempPathW(MAX_PATH, file);
    wcscat(file, L"pmc.etl");
    DeleteFileW(file);

    vector<BYTE> storage(sizeof(EVENT_TRACE_PROPERTIES) + 8192);
    auto* props = (EVENT_TRACE_PROPERTIES*)storage.data();
    auto reset = [&] {
        std::fill(storage.begin(), storage.end(), 0);
        props->Wnode.BufferSize = storage.size();
        props->Wnode.Flags = WNODE_FLAG_TRACED_GUID;
        props->Wnode.ClientContext = 1;
        props->LogFileMode = EVENT_TRACE_SYSTEM_LOGGER_MODE;
        props->BufferSize = 1024;
        props->MinimumBuffers = 64;
        props->MaximumBuffers = 256;
        props->LoggerNameOffset = sizeof *props;
        props->LogFileNameOffset = sizeof(*props) + 4096;
        wcscpy((wchar_t*)(storage.data() + props->LogFileNameOffset), file);
    };
    reset();
    ControlTraceW(0, session, props, EVENT_TRACE_CONTROL_STOP);  // left over from a killed run
    reset();
    TRACEHANDLE trace = 0;
    if (ULONG rc = StartTraceW(&trace, session, props)) {
        printf("cannot start the trace: error %lu (administrator rights?)\n", rc);
        return 1;
    }

    ULONG flags[8] = {EVENT_TRACE_FLAG_PROCESS | EVENT_TRACE_FLAG_THREAD | EVENT_TRACE_FLAG_IMAGE_LOAD};
    if (g_sample) {
        TRACE_PROFILE_INTERVAL interval{g_ids[0], (ULONG)_wtoi(argv[3])};
        check("interval", TraceSetInformation(0, kSampleInterval, &interval, sizeof interval));
        if (g_ids[0]) {
            check("source", TraceSetInformation(trace, kSampleSource, g_ids.data(), sizeof(ULONG)));
            flags[1] = kCounterProfileGroup;
        } else {
            flags[0] |= EVENT_TRACE_FLAG_PROFILE;
        }
    } else {
        check("counters", TraceSetInformation(trace, kCounterSources, g_ids.data(), g_ids.size() * sizeof(ULONG)));
        CLASSIC_EVENT_ID event{};
        event.EventGuid = kThread;
        event.Type = kContextSwitch;
        check("events", TraceSetInformation(trace, kCounterEvents, &event, sizeof event));
        flags[0] |= EVENT_TRACE_FLAG_CSWITCH;
    }
    check("flags", TraceSetInformation(trace, TraceSystemTraceEnableFlagsInfo, flags, sizeof flags));

    wstring command;
    for (int i = split + 1; i < argc; i++) command += L"\"" + wstring(argv[i]) + L"\" ";
    STARTUPINFOW si{};
    si.cb = sizeof si;
    PROCESS_INFORMATION pi{};
    if (!CreateProcessW(0, &command[0], 0, 0, TRUE, HIGH_PRIORITY_CLASS, 0, 0, &si, &pi)) {
        printf("cannot start the program: error %lu\n", GetLastError());
        ControlTraceW(trace, 0, props, EVENT_TRACE_CONTROL_STOP);
        return 1;
    }
    g_pid = pi.dwProcessId;
    WaitForSingleObject(pi.hProcess, INFINITE);
    reset();
    ControlTraceW(trace, 0, props, EVENT_TRACE_CONTROL_STOP);
    if (props->EventsLost) printf("WARNING: lost %lu events, totals are too low\n", props->EventsLost);

    LARGE_INTEGER frequency;
    QueryPerformanceFrequency(&frequency);
    g_ticksPerSecond = double(frequency.QuadPart);
    EVENT_TRACE_LOGFILEW log{};
    log.LogFileName = file;
    log.ProcessTraceMode = PROCESS_TRACE_MODE_EVENT_RECORD | PROCESS_TRACE_MODE_RAW_TIMESTAMP;
    log.EventRecordCallback = onEvent;
    TRACEHANDLE reader = OpenTraceW(&log);
    check("reading the trace", ProcessTrace(&reader, 1, 0, 0));
    CloseTrace(reader);
    DeleteFileW(file);

    if (g_sample) writeSamples(argv[4]);
    else printCounts(pi.dwThreadId);
    return 0;
}
