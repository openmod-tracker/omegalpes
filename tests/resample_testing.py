
from omegalpes.general.utils.input_data import resample_data
import random
import numpy as np

total = 240

input_list = np.array(list(range(1, 241, 1)))
dt_origin = 1./2.
dt_final = 1.

# for i in range(total):
#     input_list.append(random.random())

output_list = resample_data(input_list, dt_origin, dt_final, fill_config='interpolate')

print(output_list)