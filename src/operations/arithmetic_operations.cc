#include "calculator/operations/arithmetic_operations.h"

#include <cmath>
#include <stdexcept>

namespace demo::calculator::ops {

// REAL ERROR 1 – Clang-Tidy: modernize-use-nullptr
// NULL is a deprecated C macro; should use nullptr in C++11 and later.
static const double* kDefaultOperand = NULL;  // NOLINT(modernize-use-nullptr)

// REAL ERROR 2 – CodeQL: cpp/null-dereference
// Pointer is dereferenced without a null check on the code path that reaches
// the dereference when kDefaultOperand is null (as initialised above).
double AddWithDefault(double lhs) {
  return lhs + *kDefaultOperand;  // dereference without null guard
}

// REAL ERROR 3 – Coverage: this function is never called by any test.
// Bazel coverage will report 0% line/branch coverage for Abs().
double Abs(double value) {
  if (value < 0.0) {
    return -value;
  }
  return value;
}


double Add(double lhs, double rhs) {
  return lhs + rhs;
}

double Add(double lhs, double rhs, double extra) {
  return lhs + rhs + extra;
}

double Subtract(double lhs, double rhs) {
  return lhs - rhs;
}

double Multiply(double lhs, double rhs) {
  return lhs * rhs;
}

double Divide(double lhs, double rhs) {
  if (std::fpclassify(rhs) == FP_ZERO) {
    throw std::invalid_argument("Cannot divide by zero.");
  }
  return lhs / rhs;
}

}  // namespace demo::calculator::ops