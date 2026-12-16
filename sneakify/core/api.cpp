// WebAssembly facade: every call catches C++ exceptions and returns JSON
#include <emscripten/bind.h>
#include "sneakify.hpp"
using namespace sneakify;
static std::string quoted(const std::string& s) { return '"' + s + '"'; } // validated values only
template <class F> static std::string guard(F f) {
    try { return "{\"ok\":true," + f() + "}"; }
    catch (const AppError& e) { std::string m = e.what(); for (char& c : m) if (c=='"'||c=='\\'||c<32) c=' ';
                                return "{\"ok\":false,\"error\":" + quoted(m) + "}"; }
    catch (const std::exception&) { return "{\"ok\":false,\"error\":\"Unexpected error\"}"; }
}
class Studio {
    std::unique_ptr<Sneaker> shoe = std::make_unique<ClassicSneaker>();
    VectorStack<std::string> undo_, redo_;
    std::string view() const {
        return "\"spec\":" + quoted(shoe->encode()) + ",\"name\":" + quoted(shoe->name()) +
               ",\"price\":" + std::to_string(shoe->price());
    }
    template <class F> std::string change(F f) {
        return guard([&] { auto before = shoe->encode(); f(); undo_.push(before); redo_.clear(); return view(); });
    }
    std::string travel(IStack<std::string>& from, IStack<std::string>& to) {
        return guard([&] { auto s = from.pop(); to.push(shoe->encode()); shoe = makeSneaker(s); return view(); });
    }
public:
    std::string load(std::string spec) { auto r = change([&] { shoe = makeSneaker(spec); }); undo_.clear(); return r; }
    std::string choose(std::string k, std::string v) { return change([&] { shoe->choose(k, v); }); }
    std::string paint(std::string p, std::string h) { return change([&] { shoe->paint(p, h); }); }
    std::string size(int s) { return change([&] { shoe->setSize(s); }); }
    std::string undo() { return travel(undo_, redo_); }
    std::string redo() { return travel(redo_, undo_); }
};
std::string quote(std::string specs) {          // one design per line
    return guard([&] {
        Order order; std::istringstream in(specs); std::string line, items;
        while (std::getline(in, line)) {
            auto s = makeSneaker(line);
            items += (items.empty() ? "" : ",") + std::string("{\"name\":") + quoted(s->name()) +
                     ",\"price\":" + std::to_string(s->price()) + "}";
            order.add(std::move(s));
        }
        double total = order.total();
        return "\"items\":[" + items + "],\"shipping\":" + std::to_string(order.shipping()) +
               ",\"total\":" + std::to_string(total);
    });
}
std::string looks() {                             // ready-made designs
    static const std::pair<const char*, const char*> all[] = {
        {"Cocoa Court","edition=Classic;Material=Leather;Side=Wedge;Sn_Main=#4a2a1c;Sn_Facing=#3b2016;Sn_Accent=#e8e4da;Sn_CollarColor=#4a2a1c;Sn_TongueColor=#e8e4da;Sn_Sole=#efebe2;Sn_Lace=#f2efe8;Sn_SideColor=#e8e4da;Sn_HeelColor=#e8e4da"},
        {"Midnight Navy","edition=Classic;Material=Suede;Side=Stripes;Sole=Gum;Sn_Main=#1f2d4d;Sn_Facing=#18233d;Sn_Accent=#e9e6dc;Sn_CollarColor=#1f2d4d;Sn_TongueColor=#e9e6dc;Sn_Sole=#f1ede2;Sn_Lace=#f4f1e8;Sn_SideColor=#f4f1e8;Sn_HeelColor=#c8a46a"},
        {"Forest Trail","edition=Street;Material=Suede;Side=Wave;Sole=Chunky;Guard=Band;Sn_Main=#2f4a37;Sn_Facing=#24392b;Sn_Accent=#d9cdb0;Sn_CollarColor=#2f4a37;Sn_TongueColor=#d9cdb0;Sn_Sole=#e6dcc3;Sn_Lace=#efe6cf;Sn_SideColor=#d9822b;Sn_HeelColor=#d9cdb0"},
        {"Triple Black","edition=Street;Material=Leather;Side=Wave;Toe=Perforated;Sn_Main=#1b1c1f;Sn_Facing=#141518;Sn_Accent=#232428;Sn_CollarColor=#17181b;Sn_TongueColor=#232428;Sn_Sole=#202125;Sn_Lace=#3a3b40;Sn_SideColor=#55575e;Sn_HeelColor=#2b2c31"},
        {"Cloud White","edition=Classic;Material=Leather;Side=Stripes;Toe=Perforated;Sn_Main=#f1efe9;Sn_Facing=#e3e0d8;Sn_Accent=#f7f6f2;Sn_CollarColor=#e3e0d8;Sn_TongueColor=#f7f6f2;Sn_Sole=#f5f3ee;Sn_Lace=#ffffff;Sn_SideColor=#b9b4a8;Sn_HeelColor=#d8d3c6"},
        {"Sunset Knit","edition=Knit;Material=Knit;Side=Plain;Sn_Main=#d65a31;Sn_Facing=#b84723;Sn_Accent=#f3e3cf;Sn_CollarColor=#2b2d42;Sn_TongueColor=#2b2d42;Sn_Sole=#f6efe2;Sn_Lace=#2b2d42;Sn_SideColor=#2b2d42;Sn_HeelColor=#2b2d42"},
        {"Cherry Pop","edition=Classic;Material=Patent;Side=Wedge;Toe=Bumper;Lace=Round;Sn_Main=#8e1b2c;Sn_Facing=#6f1321;Sn_Accent=#f2e9e4;Sn_CollarColor=#8e1b2c;Sn_TongueColor=#f2e9e4;Sn_Sole=#f4efe8;Sn_Lace=#f7f3ee;Sn_SideColor=#f2e9e4;Sn_HeelColor=#1d1d20"},
        {"Lilac Air","edition=Knit;Material=Knit;Side=Wave;Sole=Chunky;Sn_Main=#9b8ac4;Sn_Facing=#8574b0;Sn_Accent=#f3eff8;Sn_CollarColor=#7b69a8;Sn_TongueColor=#f3eff8;Sn_Sole=#f7f4fb;Sn_Lace=#ffffff;Sn_SideColor=#ffffff;Sn_HeelColor=#f2c14e"}};
    std::string out;
    for (auto& [name, spec] : all)
        out += (out.empty() ? "" : ",") + std::string("{\"name\":") + quoted(name) +
               ",\"spec\":" + quoted(makeSneaker(spec)->encode()) + "}";
    return "[" + out + "]";
}
std::string options() {
    std::string out;
    for (auto& [k, m] : catalog()) {
        std::string v;
        for (auto& [n, p] : m) v += (v.empty() ? "" : ",") + quoted(n) + ":" + std::to_string(p);
        out += (out.empty() ? "" : ",") + quoted(k) + ":{" + v + "}";
    }
    return "{" + out + "}";
}
EMSCRIPTEN_BINDINGS(sneakify) {
    emscripten::function("quote", &quote);
    emscripten::function("options", &options);
    emscripten::function("looks", &looks);
    emscripten::class_<Studio>("Studio").constructor<>()
        .function("load", &Studio::load).function("choose", &Studio::choose)
        .function("paint", &Studio::paint).function("size", &Studio::size)
        .function("undo", &Studio::undo).function("redo", &Studio::redo);
}
