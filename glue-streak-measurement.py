import cv2
import numpy as np
import csv
import os

# Load image
image_path = "test_image.jpg"
image = cv2.imread(image_path)
if image is None:
    raise FileNotFoundError(f"Image not found at {image_path}")
clone = image.copy()

# --- Global Variables ---
drawing = False
prev_contour = []
contour_points = []
click_points = []
prev_clicks = []
confirmed_contour = []
confirmed_clicks = []
mode = 'draw'  # can be 'draw' or 'click'
distances = []
contour_array = np.array(contour_points)

# -- Undo logic and save stack --
def save_stack():
    global prev_contour, prev_clicks, contour_points, click_points
    if mode == 'draw':
        prev_contour.append(contour_points.copy())
        print("Saved Contour")
    elif mode == 'click':
        prev_clicks.append(click_points.copy())
        print("Saved Clicks")

def undo():
    global prev_contour, prev_clicks, contour_points, click_points 
    if(len(prev_contour) > 0) and mode == 'draw':
        contour_points = prev_contour.pop()
        print("Undid last action")
    elif(len(prev_clicks) > 0) and mode == 'click':
        click_points = prev_clicks.pop()
        print("Undid last click")
    else:
        print("Nothing to undo")

def mouse_handler(event, x, y, flags, param):
    global drawing, contour_points, click_points, mode
    # --- First Stage drawing ---
    if mode == 'draw':
        if event == cv2.EVENT_MBUTTONDOWN:
            drawing = True
            save_stack()
            contour_points.append((x, y))
    
        elif event == cv2.EVENT_MOUSEMOVE and drawing:
            contour_points.append((x, y))

        elif event == cv2.EVENT_MBUTTONUP:
            drawing = False
            contour_points.append((x, y))
            
    # --- Second Stage selection ---
    elif mode == 'click':
        if event == cv2.EVENT_MBUTTONDOWN:
            save_stack()
            click_points.append((x, y))

def distance(contours, clicks, pos):
    contour_array = np.array(contours)
    for (px, py) in clicks:
    # Find all contour points vertically below the clicked point (same x or close x)
        Matching_contour = contour_array[contour_array[:, 0] == px]
    # If exact x match is rare, allow a small x tolerance (e.g. ±2 pixels)
        if len(Matching_contour) == 0:
            Matching_contour = contour_array[np.abs(contour_array[:, 0] - px) <= 2]
        if len(Matching_contour) > 0:
            if pos == 'below':
                # Get rid of any possible outliers
                valid = Matching_contour[Matching_contour[:, 1] < py]
                if len(valid) == 1:
                    distances.append(py - valid[0,1])
                elif len(valid) > 1:
                    min_dist = np.min(py - valid[:, 1])
                    distances.append(min_dist)
                else:
                    distances.append(None)  # No matching contour above
                    print("No matching contour above")
            elif pos == 'above':
                valid = Matching_contour[Matching_contour[:, 1] > py]
                if len(valid) == 1:
                    distances.append(valid[0,1] - py)
                elif len(valid) > 1:
                    min_dist = np.min(valid[:, 1] - py)
                    distances.append(min_dist)
                else:
                    distances.append(None)  # No matching contour below
                    print("No matching contour below")
        else:
            distances.append(None)  # No match in x-range
            print("No match in x-value")


cv2.namedWindow("Image", cv2.WINDOW_NORMAL)
cv2.setMouseCallback("Image", mouse_handler)

print("Draw contour with mouse. Press 'Enter' when done. Then click to place points above/below it. Press 'q' to quit.")

while True:
    display = clone.copy()
    
    if len(contour_points) > 1:
        cv2.polylines(display, [np.array(contour_points)], isClosed=False, color=(0, 255, 0), thickness=2)
    for pt in click_points:
        cv2.circle(display, pt, 1, (255, 0, 0), -1)

    key = cv2.waitKey(10) & 0xFF

    if (key == 10 or key == 13) and mode == 'draw':
        mode = 'click'
        print("Now click to place points on the edge of each streak.")
    elif(key == 10 or key == 13) and mode == 'click':
        print("Are the click points above [a] or below [b] the contour? [a/b]")
        orientation = cv2.waitKey(0) & 0xFF
        if orientation == ord('a'):
            position = 'above'
        elif orientation == ord('b'):
            position = 'below'
        distance(contour_points, click_points, position)
        print("Add More Distances? [y/n]")
        confirmed_contour.extend(contour_points)
        confirmed_clicks.extend(click_points)
        next = cv2.waitKey(0) & 0xFF
        if next == ord('y'):
            contour_points = []
            click_points = []
            prev_contour = []
            prev_clicks = []
            mode = 'draw'
            print("Reset all. Draw contour with mouse. Press 'Enter' when done. Then click to place points above/below it.")
        elif next == ord('n'):
            # Output distances
            print("Vertical distances from clicked points to matching contour points:")
            for i, d in enumerate(distances):
                print(f"Point {confirmed_clicks[i]}: Distance = {d if d is not None else 'No matching contour point.'}")
    
            # Write to CSV
            csv_path = "points_distances.csv"
            with open(csv_path, mode='w', newline='') as file:
                writer = csv.writer(file)
                writer.writerow(["Point_X", "Point_Y", "Vertical_Distance_to_Contour"])
    
                for (x, y), dist in zip(confirmed_clicks, distances):
                    writer.writerow([x, y, dist if dist is not None else "No contour below"])
                print(f"Saved point distances to {csv_path}")
                
                # --- Compute and write average ---
                valid_distances = [d for d in distances if d is not None]  # ignore None
                if len(valid_distances) > 0:
                    avg_distance = sum(valid_distances) / len(valid_distances)
                    writer.writerow(["","",""])  # empty row for clarity
                    writer.writerow(["Average:", "", f"{avg_distance:.2f}"])
                    #--- Print to terminal ---
                    print(f"Average Vertical Distance: {avg_distance:.2f}")
                else:
                    print("No valid distances to compute average.")
            break
    elif key == ord('z'):
        undo()
    elif key == ord('q'):
        break
    cv2.imshow("Image", display)

cv2.destroyAllWindows()
