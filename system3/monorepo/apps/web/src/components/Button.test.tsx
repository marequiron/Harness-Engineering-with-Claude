import { Button } from "./Button";

test("renders its label", () => {
  expect(Button({ label: "Save" })).toBeTruthy();
});
