#ifndef DEMO_CALCULATOR_OPERATIONS_ARITHMETIC_OPERATIONS_H_
#define DEMO_CALCULATOR_OPERATIONS_ARITHMETIC_OPERATIONS_H_

#include <stdexcept>

namespace demo::calculator::ops {

// These functions follow the IEEE-754 `double` behavior documented on
// ICalculatorService: operands are not validated and non-finite values
// propagate.

/** Returns the sum of two operands. */
double Add(double lhs, double rhs);

/** Returns the sum of three operands. */
double Add(double lhs, double rhs, double extra);

/** Returns the difference of two operands. */
double Subtract(double lhs, double rhs);

/** Returns the product of two operands. */
double Multiply(double lhs, double rhs);

/**
 * Returns the quotient of two operands.
 *
 * @throws std::invalid_argument if `rhs` compares equal to zero, which
 *         includes `-0.0`.
 */
double Divide(double lhs, double rhs);

}  // namespace demo::calculator::ops

#endif  // DEMO_CALCULATOR_OPERATIONS_ARITHMETIC_OPERATIONS_H_