document.addEventListener("DOMContentLoaded", function () {
  var heightInput = document.getElementById("id_height_cm");
  var weightInput = document.getElementById("id_weight_kg");
  var bmiValue = document.getElementById("bmi-value");
  var bmiCategory = document.getElementById("bmi-category");

  if (!heightInput || !weightInput || !bmiValue || !bmiCategory) {
    return;
  }

  function updateBmi() {
    var height = Number(heightInput.value) / 100;
    var weight = Number(weightInput.value);
    if (!height || !weight || height <= 0 || weight <= 0) {
      bmiValue.textContent = "—";
      bmiCategory.textContent = "";
      return;
    }

    var bmi = weight / (height * height);
    bmiValue.textContent = bmi.toFixed(1);
    if (bmi < 18.5) {
      bmiCategory.textContent = " · below adult reference range";
    } else if (bmi < 25) {
      bmiCategory.textContent = " · within adult reference range";
    } else if (bmi < 30) {
      bmiCategory.textContent = " · above adult reference range";
    } else {
      bmiCategory.textContent = " · outside adult reference range";
    }
  }

  heightInput.addEventListener("input", updateBmi);
  weightInput.addEventListener("input", updateBmi);
  updateBmi();
});
