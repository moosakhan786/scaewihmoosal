#pragma once
#include <map>
#include <memory>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>
namespace sneakify {
// ---------- exception hierarchy ----------
struct AppError : std::runtime_error { using std::runtime_error::runtime_error; };
struct InvalidOption : AppError { using AppError::AppError; };
struct InvalidSize   : AppError { using AppError::AppError; };
struct InvalidOrder  : AppError { using AppError::AppError; };

// ---------- abstract data type: stack ----------
template <class T> class IStack {
public:
    virtual ~IStack() = default;
    virtual void push(const T&) = 0;
    virtual T pop() = 0;
    virtual bool empty() const = 0;
    virtual void clear() = 0;
};
template <class T> class VectorStack : public IStack<T> {
    std::vector<T> items;
public:
    void push(const T& v) override { items.push_back(v); }
    T pop() override {
        if (items.empty()) throw AppError("Nothing to undo or redo");
        T v = items.back(); items.pop_back(); return v;
    }
    bool empty() const override { return items.empty(); }
    void clear() override { items.clear(); }
};

// ---------- catalogue of allowed choices and extra prices ----------
using Choices = std::map<std::string, std::map<std::string, double>>;
inline const Choices& catalog() {
    static const Choices c = {
        {"Collar", {{"Slim",0},{"Padded",400},{"Double",600},{"Sock",900}}},
        {"Sole",   {{"Classic",0},{"Gum",700},{"Chunky",1200}}},
        {"Side",   {{"Plain",0},{"Wedge",350},{"Stripes",500},{"Wave",500}}},
        {"Lace",   {{"Flat",0},{"Round",150}}},
        {"Heel",   {{"Tab",0},{"Loop",200}}},
        {"Toe",    {{"Stitched",0},{"Perforated",300},{"Bumper",400}}},
        {"Guard",  {{"None",0},{"Band",350}}},
        {"Material",{{"Leather",1500},{"Suede",1800},{"Knit",700},{"Patent",2200}}}};
    return c;
}

// ---------- abstract product ----------
class Product {
    std::string name_; double base_;
    static inline int created_ = 0;              // static member
protected:
    Product(std::string n, double b) : name_(std::move(n)), base_(b) { ++created_; }
public:
    virtual ~Product() = default;
    const std::string& name() const { return name_; }
    double basePrice() const { return base_; }
    static int created() { return created_; }
    virtual double price() const = 0;            // pure virtual
};

// ---------- sneaker: encapsulated, validated state ----------
class Sneaker : public Product {
    std::map<std::string, std::string> options_, colors_;
    int size_ = 42;
protected:
    Sneaker(std::string n, double b) : Product(std::move(n), b) {
        options_ = {{"Collar","Padded"},{"Sole","Classic"},{"Side","Wedge"},{"Lace","Flat"},
                    {"Heel","Tab"},{"Toe","Stitched"},{"Guard","None"},{"Material","Leather"}};
        colors_ = {{"Sn_Main","#4a2a1c"},{"Sn_Facing","#3b2016"},{"Sn_Accent","#e8e4da"},
                   {"Sn_CollarColor","#4a2a1c"},{"Sn_TongueColor","#e8e4da"},{"Sn_Sole","#efebe2"},
                   {"Sn_Lace","#f2efe8"},{"Sn_SideColor","#e8e4da"},{"Sn_HeelColor","#e8e4da"}};
    }
public:
    virtual std::string edition() const = 0;
    virtual double craftFee() const = 0;
    void choose(const std::string& key, const std::string& value) {
        auto k = catalog().find(key);
        if (k == catalog().end() || !k->second.count(value))
            throw InvalidOption("Unknown option: " + key + " = " + value);
        options_[key] = value;
    }
    void paint(const std::string& part, const std::string& hex) {
        if (!colors_.count(part)) throw InvalidOption("Unknown part: " + part);
        if (hex.size() != 7 || hex[0] != '#' ||
            hex.find_first_not_of("0123456789abcdefABCDEF", 1) != std::string::npos)
            throw InvalidOption("Colour must look like #a1b2c3");
        colors_[part] = hex;
    }
    void setSize(int s) {
        if (s < 38 || s > 47) throw InvalidSize("Size must be between EU 38 and 47");
        size_ = s;
    }
    double price() const override {              // polymorphic via craftFee()
        double total = basePrice() + craftFee();
        for (auto& [k, v] : options_) total += catalog().at(k).at(v);
        return total;
    }
    std::string encode() const {
        std::ostringstream o;
        o << "edition=" << edition() << ";size=" << size_;
        for (auto& [k, v] : options_) o << ';' << k << '=' << v;
        for (auto& [k, v] : colors_) o << ';' << k << '=' << v;
        return o.str();
    }
    void apply(const std::string& spec) {
        std::istringstream in(spec); std::string item;
        while (std::getline(in, item, ';')) {
            auto eq = item.find('=');
            if (eq == std::string::npos) throw InvalidOption("Damaged design data");
            auto k = item.substr(0, eq), v = item.substr(eq + 1);
            if (k == "edition") continue;
            if (k == "size") {
                if (v.size() != 2 || v.find_first_not_of("0123456789") != std::string::npos)
                    throw InvalidSize("Size is not a number");
                setSize(std::stoi(v));
            } else if (k.rfind("Sn_", 0) == 0) paint(k, v);
            else choose(k, v);
        }
    }
};
class ClassicSneaker : public Sneaker {
public:
    ClassicSneaker() : Sneaker("Sneakify Court", 6499) {}
    std::string edition() const override { return "Classic"; }
    double craftFee() const override { return 0; }
};
class StreetSneaker : public Sneaker {
public:
    StreetSneaker() : Sneaker("Sneakify Street", 7499) { choose("Sole","Chunky"); choose("Side","Wave"); }
    std::string edition() const override { return "Street"; }
    double craftFee() const override { return 500; }
};
class KnitSneaker : public Sneaker {
public:
    KnitSneaker() : Sneaker("Sneakify Knit", 6999) { choose("Collar","Sock"); choose("Material","Knit"); choose("Heel","Loop"); }
    std::string edition() const override { return "Knit"; }
    double craftFee() const override { return 350; }
};
inline std::unique_ptr<Sneaker> makeSneaker(const std::string& spec) {
    std::unique_ptr<Sneaker> s;
    auto has = [&](const char* e) { return spec.rfind(std::string("edition=") + e, 0) == 0; };
    if (has("Classic")) s = std::make_unique<ClassicSneaker>();
    else if (has("Street")) s = std::make_unique<StreetSneaker>();
    else if (has("Knit")) s = std::make_unique<KnitSneaker>();
    else throw InvalidOption("Unknown edition");
    s->apply(spec);
    return s;
}

// ---------- order ----------
class Order {
    std::vector<std::unique_ptr<Sneaker>> items_;
public:
    void add(std::unique_ptr<Sneaker> s) {
        if (items_.size() >= 20) throw InvalidOrder("Maximum 20 pairs per order");
        items_.push_back(std::move(s));
    }
    double subtotal() const { double t = 0; for (auto& i : items_) t += i->price(); return t; }
    double shipping() const { return subtotal() >= 20000 ? 0 : 250; }
    double total() const {
        if (items_.empty()) throw InvalidOrder("Your cart is empty");
        return subtotal() + shipping();
    }
};
}
