#ifndef DEMO_CALCULATOR_I_CALCULATOR_SERVICE_H_
#define DEMO_CALCULATOR_I_CALCULATOR_SERVICE_H_

#include <stdexcept>

namespace demo::calculator {

/**
 * Public calculator contract for the component.
 *
 * All operations use IEEE-754 `double` arithmetic and do not validate their
 * operands: non-finite operands (NaN, +/-infinity) propagate to the result,
 * and finite results may overflow to +/-infinity or lose precision. Whether,
 * when and which floating-point exception flags are raised is unspecified.
 */
class ICalculatorService {
 public:
  virtual ~ICalculatorService() = default;

  /** Returns the sum of two operands. */
  virtual double Add(double lhs, double rhs) const = 0;

  /** Returns the sum of three operands. */
  virtual double Add(double lhs, double rhs, double extra) const = 0;

  /** Returns the difference of two operands. */
  virtual double Subtract(double lhs, double rhs) const = 0;

  /** Returns the product of two operands. */
  virtual double Multiply(double lhs, double rhs) const = 0;

  /**
   * Returns the quotient of two operands.
   *
   * @throws std::invalid_argument if `rhs` compares equal to zero, which
   *         includes `-0.0`.
   */
  virtual double Divide(double lhs, double rhs) const = 0;
};

}  // namespace demo::calculator

#endif  // DEMO_CALCULATOR_I_CALCULATOR_SERVICE_H_
