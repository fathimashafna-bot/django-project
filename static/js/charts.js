document.addEventListener("DOMContentLoaded", function () {
  var svg = document.getElementById("survival-chart");
  var dataElement = document.getElementById("survival-data");
  if (!svg || !dataElement) {
    return;
  }

  var points = JSON.parse(dataElement.textContent);
  if (!points.length) {
    return;
  }

  var namespace = "http://www.w3.org/2000/svg";
  var width = 560;
  var height = 220;
  var left = 42;
  var right = 18;
  var top = 14;
  var bottom = 35;
  var plotWidth = width - left - right;
  var plotHeight = height - top - bottom;
  var maxYears = Math.max.apply(null, points.map(function (point) { return point.years; }));

  svg.setAttribute("viewBox", "0 0 " + width + " " + height);
  svg.setAttribute("preserveAspectRatio", "none");

  function add(tag, attributes, text) {
    var node = document.createElementNS(namespace, tag);
    Object.keys(attributes).forEach(function (key) {
      node.setAttribute(key, attributes[key]);
    });
    if (text) {
      node.textContent = text;
    }
    svg.appendChild(node);
    return node;
  }

  [0, 0.25, 0.5, 0.75, 1].forEach(function (fraction) {
    var y = top + plotHeight * (1 - fraction);
    add("line", { x1: left, y1: y, x2: width - right, y2: y, stroke: "#eee7e1", "stroke-width": 1 });
    add("text", { x: left - 8, y: y + 4, "text-anchor": "end", fill: "#8a817a", "font-size": 10 }, Math.round(fraction * 100) + "%");
  });

  var coordinates = points.map(function (point) {
    return {
      x: left + (point.years / maxYears) * plotWidth,
      y: top + (1 - point.probability) * plotHeight,
      label: point.years,
      probability: point.probability
    };
  });
  var path = coordinates.map(function (point, index) {
    return (index === 0 ? "M " : "L ") + point.x + " " + point.y;
  }).join(" ");
  add("path", { d: path, fill: "none", stroke: "#6f1d3b", "stroke-width": 3, "stroke-linecap": "round", "stroke-linejoin": "round" });

  coordinates.forEach(function (point) {
    add("circle", { cx: point.x, cy: point.y, r: 5, fill: "#fffdfa", stroke: "#6f1d3b", "stroke-width": 2 });
    add("text", { x: point.x, y: height - 9, "text-anchor": "middle", fill: "#756d68", "font-size": 10 }, point.label + "y");
  });
});
